from __future__ import annotations

IDLE_YELLOW = (100, 255, 0)
WRONG_RED = (0, 255, 0)
CORRECT_GREEN = (255, 0, 0)


class SimulatorLEDAdapter:
    def __init__(self) -> None:
        self.state = "idle"
        self.color = IDLE_YELLOW
        self.event_history: list[str] = []

    def start(self) -> None:
        self.idle()

    def correct(self) -> None:
        self.state = "correct"
        self.color = CORRECT_GREEN
        self.event_history.append(self.state)

    def wrong(self) -> None:
        self.state = "wrong"
        self.color = WRONG_RED
        self.event_history.append(self.state)

    def rainbow(self) -> None:
        self.state = "rainbow"
        self.color = None
        self.event_history.append(self.state)

    def idle(self) -> None:
        self.state = "idle"
        self.color = IDLE_YELLOW
        self.event_history.append(self.state)

    def close(self) -> None:
        self.state = "off"
        self.color = (0, 0, 0)
        self.event_history.append(self.state)


