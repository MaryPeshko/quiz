from __future__ import annotations

import json
import unicodedata
from pathlib import Path
from typing import Any


class QuestionValidationError(ValueError):
    pass


def _reject_hidden_characters(value: str) -> None:
    if any(unicodedata.category(ch) in {"Cf", "Cc", "Cs"} for ch in value):
        raise QuestionValidationError("Question text contains hidden or control characters")


def load_questions(path: str | Path) -> list[dict[str, Any]]:
    with Path(path).open("r", encoding="utf-8") as file:
        raw = json.load(file)
    if not isinstance(raw, list):
        raise QuestionValidationError("Questions must be a JSON array")

    allowed_question = {"id", "position", "difficulty", "media", "image", "translations"}
    allowed_media = {"type", "format", "src", "replayable"}
    allowed_locale = {"prompt", "answers", "correct_answer"}
    positions: set[int] = set()
    ids: set[str] = set()

    for index, question in enumerate(raw, 1):
        if not isinstance(question, dict) or set(question) != allowed_question:
            raise QuestionValidationError(f"Question {index} has invalid fields")
        question_id = question["id"]
        position = question["position"]
        if not isinstance(question_id, str) or not question_id or question_id in ids:
            raise QuestionValidationError("Question ids must be unique non-empty strings")
        if (
            not isinstance(position, int) 
            or isinstance(position, bool)
            or position < 1 
            or position in positions
            ):
            raise QuestionValidationError("Question positions must be unique positive integers")
        ids.add(question_id)
        positions.add(position)

        image = question["image"]
        if not isinstance(image, str) or not image:
            raise QuestionValidationError("Question image must be a non-empty string")

        media = question["media"]
        if media is not None:
            if not isinstance(media, dict) or set(media) != allowed_media:
                raise QuestionValidationError("Question media has invalid fields")
            if media["type"] != "audio" or media["format"] != "mp3":
                raise QuestionValidationError("Only MP3 audio media is supported")
            if not isinstance(media["src"], str) or not media["src"].startswith("assets/"):
                raise QuestionValidationError("Invalid media source")
            if media["replayable"] is not True:
                raise QuestionValidationError("Challenge media must be replayable")

        translations = question["translations"]
        if not isinstance(translations, dict) or set(translations) != {"en", "de"}:
            raise QuestionValidationError("Both en and de translations are required")
        for locale, content in translations.items():
            if not isinstance(content, dict) or set(content) != allowed_locale:
                raise QuestionValidationError(f"Invalid {locale} translation fields")
            prompt = content["prompt"]
            answers = content["answers"]
            correct = content["correct_answer"]
            if not isinstance(prompt, str) or not prompt:
                raise QuestionValidationError("Prompt must be a non-empty string")
            if (
                not isinstance(answers, list) 
                or len(answers) != 4 
                or not all(isinstance(answer, str) and answer for answer in answers)
                ):
                raise QuestionValidationError("Exactly four answers are required")
            if not isinstance(correct, str) or correct not in answers:
                raise QuestionValidationError("correct_answer must exactly match an answer")
            for text in [prompt, *answers, correct]:
                _reject_hidden_characters(text)

    if positions != set(range(1, len(raw) + 1)):
        raise QuestionValidationError("Question positions must be consecutive starting at 1")
    return raw
