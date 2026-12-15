from pathlib import Path

import pytest

from birdquiz.domain.challenge import Challenge
from birdquiz.domain.freeplay import (
    Freeplay,
    QuestionAlreadyCompleted,
    QuestionTimeExpired,
    QuestionTimeNotExpired,
)
from birdquiz.domain.questions import QuestionValidationError, load_questions
from birdquiz.domain.scoring import AUDIO_LIMIT_MS, IMAGE_LIMIT_MS, score_answer, validate_nickname
from birdquiz.domain.streak import rainbow_after_streak


QUESTIONS = load_questions("data/challenge_questions.json")


def test_question_loader_accepts_authoritative_file():
    questions = load_questions("data/challenge_questions.json")
    assert len(questions) == 4
    assert questions[0]["position"] == 1


def test_freeplay_question_ids_use_freeplay_namespace():
    questions = load_questions("data/freeplay_questions.json")
    assert [question["id"] for question in questions] == [
        "freeplay-001",
        "freeplay-002",
        "freeplay-003",
        "freeplay-004",
    ]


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


def test_freeplay_uses_shuffled_deck_without_repeats_and_reshuffles():
    clock = [1_000_000_000]
    freeplay = Freeplay(
        QUESTIONS,
        shuffle=lambda deck: None,
        monotonic_ns=lambda: clock[0],
    )
    first_cycle = []

    for index in range(len(QUESTIONS)):
        first_cycle.append(freeplay.current_question_id)
        locale = freeplay.current_question["translations"]["en"]
        if freeplay.current_question["media"]:
            freeplay.start_audio_timer(freeplay.current_question_id)
        correct_index = locale["answers"].index(locale["correct_answer"])
        freeplay.submit_answer(freeplay.current_question_id, correct_index)
        if index < len(QUESTIONS) - 1:
            freeplay.next_question()

    assert len(set(first_cycle)) == len(QUESTIONS)
    freeplay.next_question()
    second_cycle = [freeplay.current_question_id]
    for _ in range(len(QUESTIONS) - 1):
        locale = freeplay.current_question["translations"]["en"]
        if freeplay.current_question["media"]:
            freeplay.start_audio_timer(freeplay.current_question_id)
        correct_index = locale["answers"].index(locale["correct_answer"])
        freeplay.submit_answer(freeplay.current_question_id, correct_index)
        if len(second_cycle) < len(QUESTIONS):
            freeplay.next_question()
            second_cycle.append(freeplay.current_question_id)

    assert len(set(second_cycle)) == len(QUESTIONS)
    assert set(second_cycle) == set(first_cycle)


def test_freeplay_timer_deadline_and_single_terminal_event():
    clock = [1_000_000_000]
    freeplay = Freeplay(
        QUESTIONS,
        shuffle=lambda deck: None,
        monotonic_ns=lambda: clock[0],
    )
    question_id = freeplay.current_question_id

    with pytest.raises(QuestionTimeNotExpired):
        freeplay.submit_no_answer(question_id)

    clock[0] += 10_001_000_000
    with pytest.raises(QuestionTimeExpired):
        freeplay.submit_answer(question_id, 0)
    result = freeplay.submit_no_answer(question_id)
    assert result.answered is False
    assert result.selected_index is None
    assert result.correct_answer == freeplay.current_question["translations"]["en"]["correct_answer"]

    with pytest.raises(QuestionAlreadyCompleted):
        freeplay.submit_no_answer(question_id)
