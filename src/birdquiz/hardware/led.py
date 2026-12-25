from __future__ import annotations

import threading
import time
from collections import deque
from dataclasses import dataclass

from pi5neo import EPixelType, Pi5Neo

MAX_BRIGHTNESS = 40


def scale_color(color: tuple[int, int, int], max_channel: int = MAX_BRIGHTNESS) -> tuple[int, int, int]:
    peak = max(color)
    if peak <= max_channel or peak == 0:
        return color
    ratio = max_channel / peak
    return tuple(round(channel * ratio) for channel in color)  # type: ignore[return-value] 

Color = tuple[int, int, int]

IDLE_YELLOW: Color = scale_color((100, 255, 0))   # -> (16, 40, 0)
WRONG_RED: Color = scale_color((0, 255, 0))       # -> (0, 40, 0)
CORRECT_GREEN: Color = scale_color((255, 0, 0))   # -> (40, 0, 0)

# The base colors for LED indices in modulo-3 groups 0, 1, and 2.
_RAINBOW_COLORS: tuple[Color, Color, Color] = (
    scale_color((0, 0, 255)),
    scale_color((255, 0, 0)),
    scale_color((0, 255, 0)),
)


@dataclass(frozen=True)
class _Command:
    effect: str
    duration_s: float = 0.0


class Pi5NeoLEDAdapter:
    """Non-blocking controller for a 50-pixel Pi5Neo WS2811 strip."""

    LED_COUNT = 50
    SPI_DEVICE = "/dev/spidev0.0"
    SPI_SPEED_KHZ = 800
    CORRECT_DURATION_S = 4.0
    WRONG_DURATION_S = 4.0
    RAINBOW_DURATION_S = 5.0
    RAINBOW_STEP_S = 0.05


    def __init__(self, driver: object | None = None) -> None:
        self._driver = driver
        self._commands: deque[_Command] = deque()
        self._condition = threading.Condition()
        self._closed = False
        self._started = False
        self._worker: threading.Thread | None = None
        self._ready = threading.Event()
        self._startup_error: Exception | None = None

    def start(self) -> None:
        with self._condition:
            if self._closed:
                raise RuntimeError("LED adapter is closed")
            if self._started:
                return
            if self._driver is None:
                self._driver = Pi5Neo(
                    self.SPI_DEVICE,
                    self.LED_COUNT,
                    self.SPI_SPEED_KHZ,
                    pixel_type=EPixelType.GRB,
                )
            self._started = True
            self._worker = threading.Thread(target=self._run, name="birdquiz-led", daemon=True)
            self._worker.start()
            self._commands.append(_Command("idle"))
            self._condition.notify()
        deadline = time.monotonic() + 2.0
        while time.monotonic() < deadline:
            if self._startup_error is not None:
                raise RuntimeError("Could not initialize Pi5Neo LED strip") from self._startup_error
            if self._ready.is_set():
                return
            time.sleep(0.005)
        raise RuntimeError("Timed out initializing Pi5Neo LED strip")

    def correct(self) -> None:
        self._enqueue("correct", self.CORRECT_DURATION_S)

    def wrong(self) -> None:
        self._enqueue("wrong", self.WRONG_DURATION_S)

    def rainbow(self) -> None:
        self._enqueue("rainbow", self.RAINBOW_DURATION_S)

    def idle(self) -> None:
        self._enqueue("idle")

    def close(self) -> None:
        with self._condition:
            if self._closed:
                return
            self._closed = True
            self._commands.clear()
            self._commands.append(_Command("close"))
            worker = self._worker
            self._condition.notify_all()
        if worker is not None:
            worker.join()
        close_driver = getattr(self._driver, "close", None)
        if callable(close_driver):
            close_driver()

    def _enqueue(self, effect: str, duration_s: float = 0.0) -> None:
        with self._condition:
            if self._closed:
                return
            if not self._started:
                self.start()
            # Keep the newest semantic effect, rather than replaying stale feedback.
            self._commands.clear()
            self._commands.append(_Command(effect, duration_s))
            self._condition.notify()

    def _run(self) -> None:
        active: _Command | None = None
        deadline = 0.0
        rainbow_phase = 0
        try:
            while True:
                with self._condition:
                    if active is not None and active.effect == "rainbow":
                        wait_s = min(self.RAINBOW_STEP_S, max(0.0, deadline - time.monotonic()))
                        self._condition.wait(timeout=wait_s)
                    elif not self._commands:
                        timeout = max(0.0, deadline - time.monotonic()) if active else None
                        self._condition.wait(timeout=timeout)

                    if self._commands:
                        command = self._commands.popleft()
                        if command.effect == "close":
                            self._fill((0, 0, 0))
                            self._update()
                            return
                        active = command
                        deadline = time.monotonic() + command.duration_s
                        rainbow_phase = 0
                        if command.effect == "rainbow":
                            self._render_rainbow(rainbow_phase)
                        elif command.effect == "idle":
                            self._fill(IDLE_YELLOW)
                        elif command.effect == "correct":
                            self._fill(CORRECT_GREEN)
                        elif command.effect == "wrong":
                            self._fill(WRONG_RED)
                        self._update()
                        self._ready.set()
                        continue

                if active is not None and active.effect != "idle" and time.monotonic() >= deadline:
                    active = _Command("idle")
                    self._fill(IDLE_YELLOW)
                    self._update()
                    continue

                if active is not None and active.effect == "rainbow":
                    if time.monotonic() >= deadline:
                        active = _Command("idle")
                        self._fill(IDLE_YELLOW)
                        self._update()
                        continue
                    rainbow_phase = (rainbow_phase + 1) % 3
                    self._render_rainbow(rainbow_phase)
                    self._update()
        except Exception as exc:
            self._startup_error = exc
            self._ready.set()

    def _render_rainbow(self, phase: int) -> None:
        self._clear()
        for index in range(self.LED_COUNT):
            color = _RAINBOW_COLORS[(index % 3 - phase) % 3]
            self._set_pixel(index, color)

    def _fill(self, color: Color) -> None:
        assert self._driver is not None
        self._driver.fill_strip(*color)

    def _clear(self) -> None:
        assert self._driver is not None
        self._driver.clear_strip()

    def _set_pixel(self, index: int, color: Color) -> None:
        assert self._driver is not None
        self._driver.set_led_color(index, *color)

    def _update(self) -> None:
        assert self._driver is not None
        # pi5neo otherwise sleeps 100 ms after each update, which would violate
        # the 50 ms chase cadence. The strip receives its own latch time in SPI.
        self._driver.update_strip(sleep_duration=None)
