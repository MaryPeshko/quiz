from __future__ import annotations

from typing import Iterable

try:
    from evdev import InputDevice, ecodes
except ImportError:
    InputDevice = None
    ecodes = None

from .ports import InputEvent


KEY_MAP = {
    2: InputEvent.B1,
    3: InputEvent.B2,
    4: InputEvent.B3,
    5: InputEvent.B4,
    50: InputEvent.MENU,
    103: InputEvent.UP,
    108: InputEvent.DOWN,
    105: InputEvent.LEFT,
    106: InputEvent.RIGHT,
}


class EvdevAdapter:
    def __init__(self, device_paths: Iterable[str] | None = None) -> None:
        if InputDevice is None:
            raise RuntimeError("evdev is not installed")
        if device_paths:
            self._devices = [InputDevice(path) for path in device_paths]
        else:
            self._devices = [device for device in InputDevice.devices if "keyboard" in (device.name or "").lower()]

    def read_event(self) -> InputEvent | None:
        for device in self._devices:
            events = device.read()
            for event in events:
                if event.type == ecodes.EV_KEY and event.value == 1:
                    return KEY_MAP.get(event.code)
        return None
