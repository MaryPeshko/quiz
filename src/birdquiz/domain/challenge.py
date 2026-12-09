from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Callable

from .scoring import AUDIO_LIMIT_MS, IMAGE_LIMIT_MS, score_answer


@dataclass
class AnswerRecord:
    question_id: str
    selected_index: int
    correct_index: int
    is_correct: bool
    elapsed_ms_monotonic: int
    awarded_score: int


@dataclass
class Challenge:
    nickname: str
    questions: list[dict]
    language: str = "en"
    challenge_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    started_at_utc: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    current_index: int = 0
    answers: list[AnswerRecord] = field(default_factory=list)
    streak: int = 0
    question_started_ns: int | None = None

    # the purpose: to distinguish image and audio question timing.
    # For an audio question, it does not start the timer.
    # it relies on start_audio_timer() to start the timer after React confirms successful playback.
    def start_current_question(
            self, monotonic_ns: Callable[[], int] | None = None
            ) -> None:
        if self.finished():
            self.question_started_ns = None
            return

        question = self.questions[self.current_index]
        media = question["media"]
        if media and media["type"] == "audio":
            self.question_started_ns = None
            return

        monotonic_ns = monotonic_ns or time.monotonic_ns
        self.question_started_ns = monotonic_ns()

    def start_audio_timer(
            self, question_id: str, monotonic_ns: Callable[[], int] | None = None
            ) -> bool:
        if question_id != self.questions[self.current_index]["id"]:
            raise ValueError("question_id does not match active question")

        question = self.questions[self.current_index]
        media = question["media"]
        if not media or media["type"] != "audio":
            raise ValueError("Question is not an audio question")
        if self.question_started_ns is not None:
            return False

        monotonic_ns = monotonic_ns or time.monotonic_ns
        self.question_started_ns = monotonic_ns()
        return True

    def submit_answer(self, question_id: str, selected_index: int, monotonic_ns: Callable[[], int] | None = None) -> AnswerRecord:
        if question_id != self.questions[self.current_index]["id"]:
            raise ValueError("question_id does not match active question")
        if not 0 <= selected_index <= 3:
            raise ValueError("selected_index must be between 0 and 3")
        if self.question_started_ns is None:
            raise RuntimeError("Question timer was not started")

        monotonic_ns = monotonic_ns or time.monotonic_ns
        elapsed_ms = (monotonic_ns() - self.question_started_ns) // 1_000_000
        question = self.questions[self.current_index]
        locale = question["translations"][self.language]
        correct_index = locale["answers"].index(locale["correct_answer"])
        is_correct = selected_index == correct_index
        media = question["media"]
        limit_ms = AUDIO_LIMIT_MS if media and media["type"] == "audio" else IMAGE_LIMIT_MS
        awarded = score_answer(is_correct=is_correct, elapsed_ms=elapsed_ms, limit_ms=limit_ms)

        if is_correct:
            self.streak += 1
        else:
            self.streak = 0
        record = AnswerRecord(question_id, selected_index, correct_index, is_correct, elapsed_ms, awarded)
        self.answers.append(record)
        self.current_index += 1
        self.question_started_ns = None
        return record

    def submit_no_answer(
            self, 
            question_id: str, 
            monotonic_ns: Callable[[], int] | None = None
        ) -> AnswerRecord:
        
        if question_id != self.questions[self.current_index]["id"]:
            raise ValueError("question_id does not match active question")
        if self.question_started_ns is None:
            raise RuntimeError("Question timer was not started")

        monotonic_ns = monotonic_ns or time.monotonic_ns
        elapsed_ms = (monotonic_ns() - self.question_started_ns) // 1_000_000
        question = self.questions[self.current_index]
        locale = question["translations"][self.language]
        correct_index = locale["answers"].index(locale["correct_answer"])

        # Use -1 to denote no selected answer in backend run records.
        record = AnswerRecord(question_id, -1, correct_index, False, elapsed_ms, 0)
        self.streak = 0
        self.answers.append(record)
        self.current_index += 1
        self.question_started_ns = None
        return record

    def finished(self) -> bool:
        return self.current_index >= len(self.questions)

    def run_payload(self, run_id: str, device_id: str) -> dict:
        if not self.finished():
            raise RuntimeError("Challenge is not finished")
        return {
            "run_id": run_id,
            "device_id": device_id,
            "nickname": self.nickname,
            "started_at_utc": self.started_at_utc,
            "finished_at_utc": datetime.now(timezone.utc).isoformat(),
            "mode": "challenge",
            "total_score": sum(answer.awarded_score for answer in self.answers),
            "total_correct": sum(answer.is_correct for answer in self.answers),
            "questions_total": len(self.questions),
            "per_question": [
                {
                    "question_id": answer.question_id,
                    "selected_index": answer.selected_index,
                    "correct_index": answer.correct_index,
                    "is_correct": answer.is_correct,
                    "elapsed_ms_monotonic": answer.elapsed_ms_monotonic,
                    "awarded_score": answer.awarded_score,
                }
                for answer in self.answers
            ],
        }
