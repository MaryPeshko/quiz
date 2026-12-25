from __future__ import annotations

import random
import time
import uuid
from dataclasses import dataclass
from typing import Callable

from .scoring import AUDIO_LIMIT_MS, IMAGE_LIMIT_MS


class FreeplayError(Exception):
    """Base exception for invalid Freeplay lifecycle operations."""


class QuestionNotActive(FreeplayError):
    pass


class QuestionAlreadyCompleted(FreeplayError):
    pass


class QuestionTimerNotStarted(FreeplayError):
    pass


class QuestionTimeNotExpired(FreeplayError):
    pass


class QuestionTimeExpired(FreeplayError):
    pass


@dataclass(frozen=True)
class FreeplayResult:
    answered: bool
    selected_index: int | None
    is_correct: bool
    correct_index: int
    correct_answer: str


class Freeplay:
    """Transient, backend-authoritative Freeplay session with a shuffled deck."""

    def __init__(
        self,
        questions: list[dict],
        language: str = "en",
        *,
        shuffle: Callable[[list[int]], None] | None = None,
        monotonic_ns: Callable[[], int] | None = None,
    ) -> None:
        if not questions:
            raise ValueError("Freeplay requires at least one question")
        self.questions = questions
        self.language = language
        self.freeplay_id = str(uuid.uuid4())
        self._shuffle = shuffle or random.shuffle
        self._monotonic_ns = monotonic_ns or time.monotonic_ns
        # list of question indices is created 
        self.deck = list(range(len(questions)))
        # shuffle
        self._shuffle(self.deck)
        self.deck_position = 0
        self.question_started_ns: int | None = None
        self.result: FreeplayResult | None = None
        self._start_question_timer()

    @property
    def current_question(self) -> dict:
        return self.questions[self.deck[self.deck_position]]

    @property
    def current_question_id(self) -> str:
        return self.current_question["id"]

    @property
    def current_limit_ms(self) -> int:
        media = self.current_question["media"]
        return AUDIO_LIMIT_MS if media and media["type"] == "audio" else IMAGE_LIMIT_MS

    @property
    def awaiting_choice(self) -> bool:
        return self.result is not None

    def set_language(self, language: str) -> None:
        self.language = language
        if self.result is not None:
            locale = self.current_question["translations"][language]
            self.result = FreeplayResult(
                answered=self.result.answered,
                selected_index=self.result.selected_index,
                is_correct=self.result.is_correct,
                correct_index=locale["answers"].index(locale["correct_answer"]),
                correct_answer=locale["correct_answer"],
            )

    def _start_question_timer(self) -> None:
        media = self.current_question["media"]
        self.question_started_ns = None if media and media["type"] == "audio" else self._monotonic_ns()

    def start_audio_timer(self, question_id: str) -> bool:
        self._require_active_question(question_id)
        media = self.current_question["media"]
        if not media or media["type"] != "audio":
            raise ValueError("Question is not an audio question")
        if self.question_started_ns is not None:
            return False
        self.question_started_ns = self._monotonic_ns()
        return True

    def _require_active_question(self, question_id: str) -> None:
        if self.awaiting_choice:
            raise QuestionAlreadyCompleted("Question is already completed")
        if question_id != self.current_question_id:
            raise QuestionNotActive("question_id does not match active question")

    def _elapsed_ms(self) -> int:
        if self.question_started_ns is None:
            raise QuestionTimerNotStarted("Question timer was not started")
        return (self._monotonic_ns() - self.question_started_ns) // 1_000_000

    def submit_answer(self, question_id: str, selected_index: int) -> FreeplayResult:
        self._require_active_question(question_id)
        if not 0 <= selected_index <= 3:
            raise ValueError("selected_index must be between 0 and 3")
        elapsed_ms = self._elapsed_ms()
        if elapsed_ms > self.current_limit_ms:
            raise QuestionTimeExpired("Question deadline has passed")

        locale = self.current_question["translations"][self.language]
        correct_index = locale["answers"].index(locale["correct_answer"])
        self.result = FreeplayResult(
            answered=True,
            selected_index=selected_index,
            is_correct=selected_index == correct_index,
            correct_index=correct_index,
            correct_answer=locale["correct_answer"],
        )
        self.question_started_ns = None
        return self.result

    def submit_no_answer(self, question_id: str) -> FreeplayResult:
        self._require_active_question(question_id)
        elapsed_ms = self._elapsed_ms()
        if elapsed_ms < self.current_limit_ms:
            raise QuestionTimeNotExpired("Question deadline has not passed")

        locale = self.current_question["translations"][self.language]
        self.result = FreeplayResult(
            answered=False,
            selected_index=None,
            is_correct=False,
            correct_index=locale["answers"].index(locale["correct_answer"]),
            correct_answer=locale["correct_answer"],
        )
        self.question_started_ns = None
        return self.result

    def next_question(self) -> dict:
        if not self.awaiting_choice:
            raise QuestionNotActive("No completed question is awaiting a choice")
        self.deck_position += 1
        if self.deck_position >= len(self.deck):
            # A fresh index list is also created
            self.deck = list(range(len(self.questions)))
            self._shuffle(self.deck)
            self.deck_position = 0
        self.result = None
        self._start_question_timer()
        return self.current_question