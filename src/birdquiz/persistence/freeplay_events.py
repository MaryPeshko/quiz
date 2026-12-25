from __future__ import annotations

import json
import os
import threading
from pathlib import Path
from typing import Any


_write_lock = threading.Lock()


def append_freeplay_event(path: Path, event: dict[str, Any]) -> None:
    """Append one complete JSON object as a line in the Free Play event log."""
    encoded = json.dumps(event, ensure_ascii=False, separators=(",", ":")) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    with _write_lock:
        with path.open("a", encoding="utf-8") as event_file:
            event_file.write(encoded)
            event_file.flush()
            os.fsync(event_file.fileno())