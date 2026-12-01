from __future__ import annotations

import math

IMAGE_LIMIT_MS = 10_000
AUDIO_LIMIT_MS = 12_000


def score_answer(*, is_correct: bool, elapsed_ms: int, limit_ms: int) -> int:
    if not is_correct or elapsed_ms < 0 or elapsed_ms > limit_ms:
        return 0
    if limit_ms <= 1500:
        raise ValueError("limit_ms must be greater than 1500")
    return max(50, 1000 - math.floor(1000 * max(0, elapsed_ms - 1500) / (limit_ms - 1500)))


def validate_nickname(nickname: str) -> bool:
    if not isinstance(nickname, str):
        return False
    import re
    return re.fullmatch(r"[a-z]{3,6}", nickname) is not None
