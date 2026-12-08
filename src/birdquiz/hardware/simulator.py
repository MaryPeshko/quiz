from __future__ import annotations

from collections import deque

from .ports import InputEvent, InputPort, deadline_msPort, AudioPort


class KeyboardSimulatorAdapter:
    KEY_MAP = {
        "m": InputEvent.MENU,
        "1": InputEvent.B1,
        "2": InputEvent.B2,
        "3": InputEvent.B3,
        "4": InputEvent.B4,
        "up": InputEvent.UP,
        "down": InputEvent.DOWN,
        "left": InputEvent.LEFT,
        "right": InputEvent.RIGHT,
    }

    def __init__(self) -> None:
        self._queue: deque[InputEvent] = deque()

    def push_key(self, key: str) -> None:
        normalized = key.strip().lower()
        if normalized not in self.KEY_MAP:
            raise ValueError(f"Unknown simulator key: {key}")
        self._queue.append(self.KEY_MAP[normalized])

    def read_event(self) -> InputEvent | None:
        return self._queue.popleft() if self._queue else None


class SimulatorLEDAdapter:
    def __init__(self) -> None:
        self.state = "idle"

    def correct(self) -> None:
        self.state = "green"

    def wrong(self) -> None:
        self.state = "red"

    def rainbow(self) -> None:
        self.state = "rainbow"

    def idle(self) -> None:
        self.state = "idle"


class SimulatorAudioAdapter:
    def __init__(self) -> None:
        self.playing_source: str | None = None

    def play(self, source: str, volume: float = 0.25) -> None:
        self.playing_source = source

    def stop(self) -> None:
        self.playing_source = None
