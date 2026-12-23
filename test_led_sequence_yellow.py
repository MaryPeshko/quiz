from __future__ import annotations

import time

from pi5neo import EPixelType, Pi5Neo


LED_COUNT = 50
SPI_DEVICE = "/dev/spidev0.0"
SPI_SPEED_KHZ = 800

IDLE_YELLOW = (100, 255, 0)
WRONG_RED = (0, 255, 0)
CORRECT_GREEN = (255, 0, 0)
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
        for _ in range(40):
             show_for(driver, IDLE_YELLOW, 1.0)
             show_for(driver, OFF, 0.5)
#            show_for(driver, WRONG_RED, 3.5)
 #           show_for(driver, OFF, 0.5)
#            show_for(driver, IDLE_YELLOW, 5.0)
  #          show_for(driver, OFF, 0.5)
#            show_for(driver, CORRECT_GREEN, 3.5)
   #         show_for(driver, OFF, 0.5)
    except KeyboardInterrupt:
        print("LED sequence interrupted.")
    finally:
        driver.fill_strip(*OFF)
        driver.update_strip(sleep_duration=None)
        driver.close()


if __name__ == "__main__":
    main()
