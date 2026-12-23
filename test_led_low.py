from __future__ import annotations

import time

from pi5neo import EPixelType, Pi5Neo


LED_COUNT = 50
SPI_DEVICE = "/dev/spidev0.0"
SPI_SPEED_KHZ = 800
MAX_BRIGHTNESS = 40


def scale_color(color: tuple[int, int, int], max_channel: int = MAX_BRIGHTNESS) -> tuple[int, int, int]:
    peak = max(color)
    if peak <= max_channel or peak == 0:
        return color
    ratio = max_channel / peak
    return tuple(round(channel * ratio) for channel in color)  # type: ignore[return-value]


# Note: with pixel_type=EPixelType.GRB, pi5neo expects logical RGB tuples,
# so your original (100, 255, 0) / (0, 255, 0) / (255, 0, 0) values were
# already double-swapping R and G if WS2811 expects GRB.
IDLE_YELLOW = scale_color((100, 255, 0))   # -> (16, 40, 0)
WRONG_RED = scale_color((0, 255, 0))       # -> (0, 40, 0)
CORRECT_GREEN = scale_color((255, 0, 0))   # -> (40, 0, 0)
OFF = (0, 0, 0)


def show_for(driver: Pi5Neo, color: tuple[int, int, int], duration_s: float) -> None:
    driver.fill_strip(*color)
    driver.update_strip(sleep_duration=None)
    time.sleep(duration_s)


def main() -> None:
    driver = Pi5Neo(
        SPI_DEVICE,
        LED_COUNT,
        SPI_SPEED_KHZ,
        pixel_type=EPixelType.GRB,
    )

    try:
        for _ in range(4):
            show_for(driver, IDLE_YELLOW, 5.0)
            # show_for(driver, OFF, 0.5)
            show_for(driver, WRONG_RED, 3.5)
            # show_for(driver, OFF, 0.5)
            show_for(driver, IDLE_YELLOW, 5.0)
            # show_for(driver, OFF, 0.5)
            show_for(driver, CORRECT_GREEN, 3.5)
            # show_for(driver, OFF, 0.5)
    except KeyboardInterrupt:
        print("LED sequence interrupted.")
    finally:
        driver.fill_strip(*OFF)
        driver.update_strip(sleep_duration=None)
        driver.close()


if __name__ == "__main__":
    main()