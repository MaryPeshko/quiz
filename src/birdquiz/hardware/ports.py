## LED abstraction
from __future__ import annotations

from typing import Protocol


# LEDPort is a Protocol: it describes the methods an LED adapter must provide, 
# rather than implementing them.
class LEDPort(Protocol):
    def start(self) -> None:
        """Initialize the adapter and show its idle state."""
        ...

    def correct(self) -> None:
        ...

    def wrong(self) -> None:
        ...

    def rainbow(self) -> None:
        ...

    def idle(self) -> None:
        ...

    def close(self) -> None:
        """Release any adapter resources."""
        ...


