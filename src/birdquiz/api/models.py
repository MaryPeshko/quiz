from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class NicknameRequest(StrictModel):
    nickname: str


class ChallengeStartRequest(StrictModel):
    nickname: str
    language: Literal["en", "de"] = "en"


class AnswerRequest(StrictModel):
    challenge_id: str
    question_id: str
    selected_index: int = Field(ge=0, le=3)


class ChallengeIdRequest(StrictModel):
    challenge_id: str


class AdminLoginRequest(StrictModel):
    pin: str = Field(min_length=4, max_length=4)


class AdminChallengeAvailabilityRequest(StrictModel):
    enabled: bool
    pin: str = Field(min_length=4, max_length=4)


class AdminStopRequest(StrictModel):
    confirm: bool
    challenge_id: str


class AudioTimerStartRequest(StrictModel):
    challenge_id: str
    question_id: str


class NoAnswerRequest(StrictModel):
    challenge_id: str
    question_id: str


class FreeplayStartRequest(StrictModel):
    language: Literal["en", "de"] = "en"


class FreeplayIdRequest(StrictModel):
    freeplay_id: str


class FreeplayTimerStartRequest(StrictModel):
    freeplay_id: str
    question_id: str


class FreeplayAnswerRequest(StrictModel):
    freeplay_id: str
    question_id: str
    selected_index: int = Field(ge=0, le=3)


class FreeplayNoAnswerRequest(StrictModel):
    freeplay_id: str
    question_id: str
