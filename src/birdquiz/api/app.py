from __future__ import annotations

import hmac
import json
import logging
import secrets
import sqlite3
import time
import uuid
from collections import defaultdict
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from ..config import Settings, load_settings
from ..domain.challenge import Challenge
from ..domain.freeplay import (
    Freeplay,
    QuestionAlreadyCompleted,
    QuestionNotActive,
    QuestionTimeExpired,
    QuestionTimeNotExpired,
    QuestionTimerNotStarted,
)
from ..domain.questions import QuestionValidationError, load_questions
from ..domain.scoring import AUDIO_LIMIT_MS, validate_nickname
from ..persistence.database import Database
from ..persistence.challenge_events import append_challenge_event
from ..persistence.freeplay_events import append_freeplay_event
from ..persistence.repository import LeaderboardRepository
from ..hardware.ports import LEDPort
from ..hardware.simulator import SimulatorLEDAdapter
from .models import (
    AudioPlaybackErrorRequest,
    AdminChallengeAvailabilityRequest,
    AdminLoginRequest,
    AdminStopRequest,
    AnswerRequest,
    ChallengeIdRequest,
    ChallengeStartRequest,
    NicknameRequest,
    AudioTimerStartRequest,
    NoAnswerRequest,
    FreeplayAnswerRequest,
    FreeplayIdRequest,
    FreeplayNoAnswerRequest,
    FreeplayStartRequest,
    FreeplayTimerStartRequest,
)

# configuring Content Security Policy (CSP), an HTTP security mechanism that helps 
# protect the web application against attacks such as Cross-Site Scripting (XSS)
STRICT_CSP = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self'; "
    "img-src 'self' data:; "
    "media-src 'self'; "
    "connect-src 'self'; "
    "object-src 'none'; "
    "frame-ancestors 'none'; "
    "base-uri 'none'"
    )
MAX_BODY = 64 * 1024
logger = logging.getLogger("birdquiz.api")
AUDIO_ERROR_LOG_PATH = Path(__file__).resolve().parents[3] / "logs" / "birdquiz.log"


def utc_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def error_response(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status, 
        content={"accepted": False, "error": {"code": code, "message": message}}
    )


def public_question(question: dict, language: str) -> dict:
    locale = question["translations"][language]
    return {
        "id": question["id"],
        "position": question["position"],
        "difficulty": question["difficulty"],
        "media": question["media"],
        "image": question["image"],
        "prompt": locale["prompt"],
        "answers": locale["answers"],
    }


def load_optional_freeplay_questions(path: str | Path) -> tuple[list[dict] | None, str | None]:
    try:
        questions = load_questions(path)
    except FileNotFoundError:
        reason = "question file is missing"
    except json.JSONDecodeError:
        reason = "question file contains invalid JSON"
    except (OSError, UnicodeError, QuestionValidationError) as exc:
        reason = f"question data could not be loaded ({exc})"
    else:
        if questions:
            return questions, None
        reason = "question file contains no questions"

    logger.warning("Freeplay is unavailable: %s (%s)", reason, path)
    return None, reason


def create_app(settings: Settings | None = None, led: LEDPort | None = None) -> FastAPI:
    settings = settings or load_settings()
    if led is None:
        if settings.app_env == "production":
            from ..hardware.led import Pi5NeoLEDAdapter

            led = Pi5NeoLEDAdapter()
        else:
            led = SimulatorLEDAdapter()
    database = Database(settings.database_path)
    repository = LeaderboardRepository(database, settings.birdquiz_csv_path)
    questions = load_questions("data/challenge_questions.json")
    freeplay_questions, freeplay_questions_error = load_optional_freeplay_questions(
        "data/freeplay_questions.json"
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        try:
            repository.set_challenge_enabled(False)
            app.state.led.start()
            yield
        finally:
            for challenge in app.state.challenges.values():
                record_challenge_session(
                    challenge,
                    status="interrupted",
                    termination_reason="server_shutdown",
                )
            app.state.led.close()
            database.close()

    app = FastAPI(title="Bird Quiz Local API", lifespan=lifespan)
    app.state.settings = settings
    app.state.led = led
    app.state.database = database
    app.state.repository = repository
    app.state.questions = questions
    app.state.freeplay_questions = freeplay_questions
    app.state.freeplay_questions_error = freeplay_questions_error
    app.state.freeplay_session = None
    app.state.challenges = {} # dict[str, Challenge]
    app.state.admin_sessions = {} # dict[str, float]
    app.state.request_times = defaultdict(list) # dict[str, list[float]] 
    app.state.login_failures = defaultdict(list) # dict[str, list[float]]

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://127.0.0.1"],
        allow_methods=["GET", "POST"],
        allow_headers=["content-type", "cookie"],
        allow_credentials=True,
    )

    @app.middleware("http")
    async def security_middleware(request: Request, call_next):
        peer_host = request.client.host if request.client else ""
        if peer_host not in {"127.0.0.1", "::1", "testclient", "localhost"}:
            return error_response(403, "LOOPBACK_ONLY", "The local API is only available on loopback")
        if request.method in {"POST", "PUT", "PATCH"}:
            length = request.headers.get("content-length")
            if length:
                try:
                    if int(length) > MAX_BODY:
                        return error_response(413, "REQUEST_TOO_LARGE", "Request body exceeds 64 KiB")
                except ValueError:
                    return error_response(400, "INVALID_REQUEST", "Invalid Content-Length")
            body = await request.body()
            if len(body) > MAX_BODY:
                return error_response(413, "REQUEST_TOO_LARGE", "Request body exceeds 64 KiB")
        response = await call_next(request)
        csp_mode = settings.csp_mode
        if csp_mode == "strict":
            response.headers["Content-Security-Policy"] = STRICT_CSP
        elif csp_mode == "relaxed":
            # Keep CSP on API responses, but skip docs/OpenAPI endpoints for Swagger UI compatibility.
            if request.url.path not in {"/docs", "/openapi.json"}:
                response.headers["Content-Security-Policy"] = STRICT_CSP
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        return response

    def require_admin(request: Request) -> None:
        session = request.cookies.get("birdquiz_admin")
        expires = app.state.admin_sessions.get(session or "")
        if expires is None or expires <= time.monotonic():
            app.state.admin_sessions.pop(session or "", None)
            raise HTTPException(
                status_code=401, 
                detail={"code": "ADMIN_SESSION_REQUIRED", "message": "Admin login required"}
                )

    def verify_admin_pin(host: str, pin: str, action: str) -> JSONResponse | None:
        now = time.monotonic()
        failures = app.state.login_failures[host]
        failures[:] = [stamp for stamp in failures if now - stamp < 300]
        if len(failures) >= 5:
            repository.log_admin(action, False, "rate_limited")
            return error_response(429, "ADMIN_LOGIN_RATE_LIMITED", "Too many failed PIN attempts")
        if not hmac.compare_digest(pin, settings.birdquiz_admin_pin):
            failures.append(now)
            repository.log_admin(action, False, None)
            return error_response(401, "INVALID_ADMIN_PIN", "Invalid PIN")
        app.state.login_failures.pop(host, None)
        return None

    def get_freeplay(freeplay_id: str) -> Freeplay | None:
        session = app.state.freeplay_session
        if session is None or session.freeplay_id != freeplay_id:
            return None
        return session

    def freeplay_unavailable_response() -> JSONResponse:
        reason = app.state.freeplay_questions_error or "question data is unavailable"
        return error_response(
            503,
            "FREEPLAY_UNAVAILABLE",
            f"Freeplay is unavailable: {reason}. Check data/freeplay_questions.json.",
        )

    def freeplay_result_payload(session: Freeplay) -> dict:
        result = session.result
        if result is None:
            raise RuntimeError("Freeplay result is not available")
        return {
            "answered": result.answered,
            "selected_index": result.selected_index,
            "is_correct": result.is_correct,
            "correct_index": result.correct_index,
            "correct_answer": result.correct_answer,
        }

    def record_freeplay_event(session: Freeplay) -> None:
        result = session.result
        if result is None:
            raise RuntimeError("Freeplay result is not available")
        question = session.current_question
        answers = question["translations"][session.language]["answers"]
        selected_index = result.selected_index
        append_freeplay_event(settings.freeplay_events_path, {
            "schema_version": 1,
            "event_id": str(uuid.uuid4()),
            "timestamp_utc": utc_iso(),
            "freeplay_id": session.freeplay_id,
            "question_id": question["id"],
            "language": session.language,
            # answer_id is the zero-based choice position; it is null for a timeout.
            "answer_id": selected_index,
            "answer_text": answers[selected_index] if selected_index is not None else None,
            "correct": result.is_correct if result.answered else None,
            "correct_answer_id": result.correct_index,
            "correct_answer": result.correct_answer,
        })

    def challenge_answer_payload(challenge: Challenge, answer) -> dict:
        question = next(
            question for question in challenge.questions
            if question["id"] == answer.question_id
        )
        locale = question["translations"][challenge.language]
        selected_index = answer.selected_index
        return {
            "question_id": answer.question_id,
            "answer_id": selected_index if selected_index >= 0 else None,
            "answer_text": locale["answers"][selected_index] if selected_index >= 0 else None,
            "answered": selected_index >= 0,
            "correct_answer_id": answer.correct_index,
            "correct_answer": locale["answers"][answer.correct_index],
            "correct": answer.is_correct,
        }

    def challenge_snapshot(
        challenge: Challenge,
        *,
        status: str,
        termination_reason: str | None = None,
    ) -> dict:
        per_question = [challenge_answer_payload(challenge, answer) for answer in challenge.answers]
        return {
            "event_id": str(uuid.uuid4()),
            "timestamp_utc": utc_iso(),
            "event_type": "session_snapshot",
            "status": status,
            "termination_reason": termination_reason,
            "challenge_id": challenge.challenge_id,
            "nickname": challenge.nickname,
            "questions_answered": len(challenge.answers),
            "current_question_id": (
                None if challenge.finished()
                else challenge.questions[challenge.current_index]["id"]
            ),
            "per_question": per_question,
        }

    def write_challenge_event(event: dict) -> None:
        try:
            append_challenge_event(settings.challenge_events_path, event)
        except OSError:
            logger.exception("Could not write challenge event to %s", settings.challenge_events_path)

    def record_challenge_session(
        challenge: Challenge,
        *,
        status: str,
        termination_reason: str | None = None,
    ) -> None:
        write_challenge_event(challenge_snapshot(
            challenge,
            status=status,
            termination_reason=termination_reason,
        ))

    def record_challenge_answer(challenge: Challenge, answer) -> None:
        event = {
            "event_id": str(uuid.uuid4()),
            "timestamp_utc": utc_iso(),
            "event_type": "answer",
            "challenge_id": challenge.challenge_id,
            "nickname": challenge.nickname,
            **challenge_answer_payload(challenge, answer),
        }
        write_challenge_event(event)
        record_challenge_session(challenge, status="in_progress")

    @app.exception_handler(RequestValidationError)
    async def validation_handler(request: Request, exc: RequestValidationError):
        return error_response(400, "INVALID_REQUEST", "Request validation failed")

    @app.exception_handler(HTTPException)
    async def http_handler(request: Request, exc: HTTPException):
        # below is Python ternary operator
        # value_if_true if condition else value_if_false
        # if exc.detail is a dictionary then assign exc.detail to detail
        detail = exc.detail if isinstance(exc.detail, dict) else {
            "code": "HTTP_ERROR", "message": str(exc.detail)
            }
        return JSONResponse(status_code=exc.status_code, content={"accepted": False, "error": detail})

    @app.get("/api/health")
    async def health():
        return {"status": "ok", "challenge_questions_loaded": len(questions), "database_ready": True}

    @app.post("/api/client-errors/audio")
    async def log_audio_playback_error(body: AudioPlaybackErrorRequest):
        log_path = AUDIO_ERROR_LOG_PATH
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open("a", encoding="utf-8") as log_file:
            log_file.write(
                f"{utc_iso()} ERROR audio_unavailable screen={body.screen} "
                f"question_id={body.question_id} reason={body.reason}\n"
            )

        if body.screen == "challenge" and body.session_id:
            challenge = app.state.challenges.get(body.session_id)
            if (
                challenge is not None
                and challenge.questions[challenge.current_index]["id"] == body.question_id
            ):
                record_challenge_session(
                    challenge,
                    status="interrupted",
                    termination_reason="audio_unavailable",
                )
                app.state.challenges.pop(body.session_id, None)
        elif body.screen == "freeplay" and body.session_id:
            session = get_freeplay(body.session_id)
            if session is not None and session.current_question_id == body.question_id:
                app.state.freeplay_session = None

        logger.error(
            "Question audio unavailable: screen=%s question_id=%s reason=%s",
            body.screen,
            body.question_id,
            body.reason,
        )
        return {"accepted": True}

    @app.get("/api/config")
    async def config():
        return {
            "default_language": "en",
            "challenge_enabled": repository.challenge_enabled(),
            "challenge_question_count": len(questions),
            "challenge_max_score": len(questions) * 1000,
            "image_limit_ms": 10000,
            "audio_limit_ms": 12000,
            "result_auto_return_ms": 10000,
        }

    @app.get("/api/questions/challenge")
    async def challenge_questions(language: str = "en"):
        if language not in {"en", "de"}:
            return error_response(400, "INVALID_LANGUAGE", "Language must be en or de")
        return {
            "language": language, 
            "questions": [public_question(question, language) for question in questions]
            }

    @app.post("/api/freeplay/start")
    async def start_freeplay(body: FreeplayStartRequest):
        if app.state.freeplay_questions is None:
            return freeplay_unavailable_response()
        # new session
        session = app.state.freeplay_session
        if session is None:
            session = Freeplay(freeplay_questions, body.language)
            app.state.freeplay_session = session
        else:
            session.set_language(body.language)
        if session.awaiting_choice:
            # A completed question is passed even if the player left before
            # choosing "New question". Advance once when Freeplay is re-entered.
            session.next_question()
        return {
            "accepted": True,
            "freeplay_id": session.freeplay_id,
            "status": "question_active",
            "question": public_question(session.current_question, session.language),
        }

    @app.post("/api/freeplay/timer/start")
    async def start_freeplay_audio_timer(body: FreeplayTimerStartRequest):
        if app.state.freeplay_questions is None:
            return freeplay_unavailable_response()
        session = get_freeplay(body.freeplay_id)
        if session is None:
            return error_response(404, "FREEPLAY_SESSION_NOT_FOUND", "Freeplay session was not found")
        try:
            started = session.start_audio_timer(body.question_id)
        except QuestionAlreadyCompleted as exc:
            return error_response(409, "QUESTION_ALREADY_COMPLETED", str(exc))
        except QuestionNotActive as exc:
            return error_response(400, "QUESTION_NOT_ACTIVE", str(exc))
        except ValueError as exc:
            return error_response(400, "INVALID_AUDIO_QUESTION", str(exc))
        return {
            "accepted": True,
            "timer_started": started,
            "limit_ms": AUDIO_LIMIT_MS,
        }

    @app.post("/api/freeplay/answer")
    async def submit_freeplay_answer(body: FreeplayAnswerRequest):
        if app.state.freeplay_questions is None:
            return freeplay_unavailable_response()
        session = get_freeplay(body.freeplay_id)
        if session is None:
            return error_response(404, "FREEPLAY_SESSION_NOT_FOUND", "Freeplay session was not found")
        try:
            result = session.submit_answer(body.question_id, body.selected_index)
        except QuestionAlreadyCompleted as exc:
            return error_response(409, "QUESTION_ALREADY_COMPLETED", str(exc))
        except QuestionNotActive as exc:
            return error_response(400, "QUESTION_NOT_ACTIVE", str(exc))
        except QuestionTimerNotStarted as exc:
            return error_response(409, "QUESTION_TIMER_NOT_STARTED", str(exc))
        except QuestionTimeExpired as exc:
            return error_response(409, "QUESTION_TIME_EXPIRED", str(exc))
        record_freeplay_event(session)
        if result.is_correct:
            app.state.led.correct()
        else:
            app.state.led.wrong()
        return {"accepted": True, **freeplay_result_payload(session)}

    @app.post("/api/freeplay/no-answer")
    async def submit_freeplay_no_answer(body: FreeplayNoAnswerRequest):
        if app.state.freeplay_questions is None:
            return freeplay_unavailable_response()
        session = get_freeplay(body.freeplay_id)
        if session is None:
            return error_response(404, "FREEPLAY_SESSION_NOT_FOUND", "Freeplay session was not found")
        try:
            session.submit_no_answer(body.question_id)
        except QuestionAlreadyCompleted as exc:
            return error_response(409, "QUESTION_ALREADY_COMPLETED", str(exc))
        except QuestionNotActive as exc:
            return error_response(400, "QUESTION_NOT_ACTIVE", str(exc))
        except QuestionTimerNotStarted as exc:
            return error_response(409, "QUESTION_TIMER_NOT_STARTED", str(exc))
        except QuestionTimeNotExpired as exc:
            return error_response(409, "QUESTION_TIME_NOT_EXPIRED", str(exc))
        record_freeplay_event(session)
        app.state.led.wrong()
        return {"accepted": True, **freeplay_result_payload(session)}

    @app.post("/api/freeplay/next")
    async def next_freeplay_question(body: FreeplayIdRequest):
        if app.state.freeplay_questions is None:
            return freeplay_unavailable_response()
        session = get_freeplay(body.freeplay_id)
        if session is None:
            return error_response(404, "FREEPLAY_SESSION_NOT_FOUND", "Freeplay session was not found")
        try:
            next_question = session.next_question()
        except QuestionNotActive as exc:
            return error_response(409, "FREEPLAY_CHOICE_NOT_AVAILABLE", str(exc))
        return {
            "accepted": True,
            "question": public_question(next_question, session.language),
        }

    @app.post("/api/nicknames/validate")
    async def validate_nickname_request(body: NicknameRequest, request: Request):
        if not validate_nickname(body.nickname):
            return error_response(
                400, "INVALID_NICKNAME_FORMAT", "Nickname must contain 3 to 6 lowercase letters"
                )
        if repository.nickname_used(body.nickname):
            return error_response(409, "NICKNAME_ALREADY_USED", "Nickname is already used")
        return {"accepted": True, "nickname": body.nickname}

    @app.post("/api/challenges/start")
    async def start_challenge(body: ChallengeStartRequest, request: Request):
        if not repository.challenge_enabled():
            return error_response(403, "CHALLENGE_NOT_ACTIVE", "Challenge tournament is not active")
        if not validate_nickname(body.nickname):
            return error_response(
                400, "INVALID_NICKNAME_FORMAT", "Nickname must contain 3 to 6 lowercase letters"
                )
        if repository.nickname_used(body.nickname):
            return error_response(409, "NICKNAME_ALREADY_USED", "Nickname is already used")
        challenge = Challenge(body.nickname, questions, body.language)
        challenge.start_current_question()
        app.state.challenges[challenge.challenge_id] = challenge
        record_challenge_session(challenge, status="in_progress")
        return {
            "accepted": True,
            "challenge_id": challenge.challenge_id,
            "questions_total": len(questions),
            "first_question": public_question(questions[0], body.language),
        }

    @app.post("/api/challenges/answer")
    async def submit_answer(body: AnswerRequest, request: Request):
        challenge = app.state.challenges.get(body.challenge_id)
        if challenge is None:
            return error_response(404, "ACTIVE_CHALLENGE_NOT_FOUND", "Active challenge was not found")
        if challenge.finished():
            return error_response(409, "ANSWER_ALREADY_SUBMITTED", "Challenge is already finished")
        try:
            record = challenge.submit_answer(body.question_id, body.selected_index)
        except (ValueError, RuntimeError) as exc:
            code = "QUESTION_NOT_ACTIVE" if "question_id" in str(exc) else "ANSWER_OUT_OF_RANGE"
            return error_response(400, code, str(exc))
        record_challenge_answer(challenge, record)
        if record.is_correct:
            if challenge.streak >= 3:
                app.state.led.rainbow()
            else:
                app.state.led.correct()
        else:
            app.state.led.wrong()
        next_question = None
        if not challenge.finished():
            challenge.start_current_question()
            next_question = public_question(challenge.questions[challenge.current_index], challenge.language)
        return {
            "accepted": True, 
            "is_correct": record.is_correct, 
            "correct_index": record.correct_index,
            "awarded_score": record.awarded_score, 
            "next_question": next_question
            }

    @app.post("/api/challenges/no-answer")
    async def submit_no_answer(body: NoAnswerRequest, request: Request):
        challenge = app.state.challenges.get(body.challenge_id)
        if challenge is None:
            return error_response(404, "ACTIVE_CHALLENGE_NOT_FOUND", "Active challenge was not found")
        if challenge.finished():
            return error_response(409, "ANSWER_ALREADY_SUBMITTED", "Challenge is already finished")
        try:
            record = challenge.submit_no_answer(body.question_id)
        except ValueError as exc:
            return error_response(400, "QUESTION_NOT_ACTIVE", str(exc))
        except RuntimeError as exc:
            return error_response(409, "QUESTION_TIMER_NOT_STARTED", str(exc))

        record_challenge_answer(challenge, record)
        app.state.led.wrong()

        next_question = None
        if not challenge.finished():
            challenge.start_current_question()
            next_question = public_question(
                challenge.questions[challenge.current_index], challenge.language
            )

        return {
            "accepted": True,
            "correct_index": record.correct_index,
            "awarded_score": record.awarded_score,
            "next_question": next_question,
        }

    @app.post("/api/challenges/finish")
    async def finish_challenge(body: ChallengeIdRequest):
        challenge = app.state.challenges.get(body.challenge_id)
        if challenge is None:
            return error_response(404, "ACTIVE_CHALLENGE_NOT_FOUND", "Active challenge was not found")
        if not challenge.finished():
            return error_response(409, "CHALLENGE_INCOMPLETE", "Challenge is incomplete")
        run_id = str(uuid.uuid4())
        payload = challenge.run_payload(run_id, settings.birdquiz_device_id)
        try:
            repository.save_run(payload)
        except (sqlite3.IntegrityError, ValueError) as exc:
            return error_response(409, "NICKNAME_ALREADY_USED", str(exc))
        record_challenge_session(
            challenge,
            status="completed",
            termination_reason="completed",
        )
        placement = repository.placement(run_id)
        app.state.challenges.pop(body.challenge_id, None)
        if 1 <= placement <= 10:
            app.state.led.rainbow()
        return {
            "accepted": True,
            "run_id": run_id,
            "nickname": challenge.nickname,
            "total_score": payload["total_score"],
            "total_correct": payload["total_correct"],
            "questions_total": payload["questions_total"],
            "placement": placement,
            "top_10": repository.top_10(),
        }

    @app.get("/api/leaderboard/local")
    async def local_leaderboard():
        return {"records": repository.top_10()}

    @app.post("/api/admin/login")
    async def admin_login(body: AdminLoginRequest, request: Request, response: Response):
        host = request.client.host if request.client else "unknown"
        pin_error = verify_admin_pin(host, body.pin, "admin_login")
        if pin_error is not None:
            return pin_error
        session_id = secrets.token_urlsafe(32)
        expires = time.monotonic() + 15 * 60
        app.state.admin_sessions[session_id] = expires
        repository.log_admin("admin_login", True, None)
        response.set_cookie("birdquiz_admin", session_id, httponly=True, samesite="strict", max_age=900)
        return {"accepted": True, "session_expires_at_utc": datetime.now(timezone.utc).isoformat()}

    @app.get("/api/admin/challenge/availability")
    async def admin_challenge_availability(_: None = Depends(require_admin)):
        return {"accepted": True, "enabled": repository.challenge_enabled()}

    @app.post("/api/admin/challenge/availability")
    async def set_admin_challenge_availability(
        body: AdminChallengeAvailabilityRequest,
        request: Request,
        _: None = Depends(require_admin),
    ):
        host = request.client.host if request.client else "unknown"
        pin_error = verify_admin_pin(host, body.pin, "challenge_availability")
        if pin_error is not None:
            return pin_error
        repository.set_challenge_enabled(body.enabled)
        action = "challenge_enabled" if body.enabled else "challenge_disabled"
        repository.log_admin(action, True, None)
        return {"accepted": True, "enabled": body.enabled}

    @app.post("/api/admin/challenge/start")
    async def admin_challenge_start(request: Request, _: None = Depends(require_admin)):
        repository.log_admin("challenge_start", True, None)
        return {"accepted": True, "status": "challenge_ready"}

    @app.post("/api/admin/challenge/stop")
    async def admin_challenge_stop(
        body: AdminStopRequest, 
        request: Request, _: None = Depends(require_admin)
        ):
        if not body.confirm:
            repository.log_admin("challenge_stop", False, "not_confirmed")
            return error_response(400, "STOP_CONFIRMATION_REQUIRED", "Confirmation is required")
        if body.challenge_id not in app.state.challenges:
            repository.log_admin("challenge_stop", False, "active_challenge_not_found")
            return error_response(404, "ACTIVE_CHALLENGE_NOT_FOUND", "Active challenge was not found")
        challenge = app.state.challenges.pop(body.challenge_id)
        record_challenge_session(
            challenge,
            status="interrupted",
            termination_reason="admin_stop",
        )
        repository.log_admin("challenge_stop", True, None)
        return {
            "accepted": True,
            "status": "challenge_stopped",
            "challenge_id": body.challenge_id,
        }

    @app.post("/api/admin/logout")
    async def admin_logout(
        request: Request, 
        response: Response, _: None = Depends(require_admin)
        ):
        session = request.cookies.get("birdquiz_admin")
        app.state.admin_sessions.pop(session or "", None)
        response.delete_cookie("birdquiz_admin")
        repository.log_admin("admin_logout", True, None)
        return {"accepted": True}

    @app.post("/api/challenges/timer/start")
    async def start_audio_timer(body: AudioTimerStartRequest, request: Request):
        challenge = app.state.challenges.get(body.challenge_id)
        if challenge is None:
            return error_response(404, "ACTIVE_CHALLENGE_NOT_FOUND", "Active challenge was not found")
        if challenge.finished():
            return error_response(409, "ANSWER_ALREADY_SUBMITTED", "Challenge is already finished")
        try:
            started = challenge.start_audio_timer(body.question_id)
        except ValueError as exc:
            code = "QUESTION_NOT_ACTIVE" if "question_id" in str(exc) else "INVALID_AUDIO_QUESTION"
            return error_response(400, code, str(exc))
        return {
            "accepted": True,
            "timer_started": started,
            "limit_ms": AUDIO_LIMIT_MS,
        }

    return app


app = create_app()
