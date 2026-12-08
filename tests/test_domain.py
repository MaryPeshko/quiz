from pathlib import Path

import pytest

from birdquiz.domain.challenge import Challenge
from birdquiz.domain.questions import QuestionValidationError, load_questions
from birdquiz.domain.scoring import AUDIO_LIMIT_MS, IMAGE_LIMIT_MS, score_answer, validate_nickname
from birdquiz.domain.streak import rainbow_after_streak


QUESTIONS = load_questions("data/challenge_questions.json")


def test_question_loader_accepts_authoritative_file():
    questions = load_questions("data/challenge_questions.json")
    assert len(questions) == 4
    assert questions[0]["position"] == 1


def test_question_loader_rejects_hidden_character(tmp_path: Path):
    path = tmp_path / "questions.json"
    path.write_text('[{"id":"x","position":1,"difficulty":"easy","media":null,"image":"x.jpg","translations":{"en":{"prompt":"P","answers":["A","B","C","D"],"correct_answer":"A"},"de":{"prompt":"P\\u200b","answers":["A","B","C","D"],"correct_answer":"A"}}}]', encoding="utf-8")
    with pytest.raises(QuestionValidationError):
        load_questions(path)


@pytest.mark.parametrize(
    ("is_correct", "elapsed", "limit", "expected"),
    [(True, 1500, IMAGE_LIMIT_MS, 1000), (True, 10000, IMAGE_LIMIT_MS, 50),
     (True, 5750, IMAGE_LIMIT_MS, 500), (False, 1500, IMAGE_LIMIT_MS, 0),
     (True, 10001, IMAGE_LIMIT_MS, 0), (True, 12000, AUDIO_LIMIT_MS, 50)],
)
def test_scoring_boundaries(is_correct, elapsed, limit, expected):
    assert score_answer(is_correct=is_correct, elapsed_ms=elapsed, limit_ms=limit) == expected


@pytest.mark.parametrize("nickname", ["abc", "peter", "abcdef"])
def test_valid_nicknames(nickname):
    assert validate_nickname(nickname)


@pytest.mark.parametrize("nickname", ["ab", "abcdefg", "ABC", "p3ter", " peter"])
def test_invalid_nicknames(nickname):
    assert not validate_nickname(nickname)


def test_streak_rainbow_trigger():
    assert not rainbow_after_streak(2)
    assert rainbow_after_streak(3)


def test_challenge_timer_and_run_payload():
    challenge = Challenge("peter", QUESTIONS, "en")
    clock = iter([1_000_000_000, 3_000_000_000])
    challenge.start_current_question(lambda: next(clock))
    record = challenge.submit_answer("challenge-001", 3, lambda: next(clock))
    assert record.is_correct
    assert record.elapsed_ms_monotonic == 2000
    assert challenge.streak == 1


def test_audio_timer_starts_once():
    audio_question = next(question for question in QUESTIONS if question["media"] and question["media"]["type"] == "audio")
    challenge = Challenge("peter", [audio_question], "en")
    clock = iter([1_000_000_000])

    challenge.start_current_question(lambda: next(clock))
    assert challenge.question_started_ns is None
    assert challenge.start_audio_timer(audio_question["id"], lambda: next(clock)) is True
    assert challenge.question_started_ns == 1_000_000_000

    assert challenge.start_audio_timer(audio_question["id"], lambda: next(clock)) is False
    assert challenge.question_started_ns == 1_000_000_000
