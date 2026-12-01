from __future__ import annotations

from enum import Enum
from typing import Protocol


class InputEvent(str, Enum):
    MENU = "menu"
    B1 = "b1"
    B2 = "b2"
    B3 = "b3"
    B4 = "b4"
    UP = "up"
    DOWN = "down"
    LEFT = "left"
    RIGHT = "right"


class InputPort(Protocol):
    def read_event(self) -> InputEvent | None:
        ...


class LEDPort(Protocol):
    def correct(self) -> None:
        ...

    def wrong(self) -> None:
        ...

    def rainbow(self) -> None:
        ...

    def idle(self) -> None:
        ...


class AudioPort(Protocol):
    def play(self, source: str, volume: float = 0.25) -> None:
        ...

    def stop(self) -> None:
        ...
