import importlib
import json
import secrets
import os
import time

import pytest
from fastapi.testclient import TestClient

# The module-level ASGI app is created during import. Provide an ephemeral test
# PIN before importing it so tests never depend on a developer's real env file.
os.environ["BIRDQUIZ_ADMIN_PIN"] = f"{secrets.randbelow(10_000):04d}"

from birdquiz.api.app import create_app
from birdquiz.config import Settings


@pytest.fixture(autouse=True)
def admin_pin_env(monkeypatch):
    pin = f"{secrets.randbelow(10_000):04d}"
    monkeypatch.setenv("BIRDQUIZ_ADMIN_PIN", pin)
    return pin


def isolated_app(tmp_path):
    return create_app(Settings(
        app_env="development",
        birdquiz_database_path=str(tmp_path / "test.sqlite3"),
        birdquiz_csv_path=str(tmp_path / "leaderboard.csv"),
        birdquiz_freeplay_events_path=str(tmp_path / "freeplay_events.jsonl"),
        birdquiz_challenge_events_path=str(tmp_path / "challenge_events.jsonl"),
    ))


def test_health_config_and_leaderboard(tmp_path):
    app = isolated_app(tmp_path)
    with TestClient(app) as client:
        health = client.get("/api/health")
        assert health.status_code == 200
        assert health.json()["status"] == "ok"

        config = client.get("/api/config")
        assert config.status_code == 200
        assert config.json()["challenge_question_count"] == 4
        assert config.json()["challenge_enabled"] is False

        leaderboard = client.get("/api/leaderboard/local")
        assert leaderboard.status_code == 200
        assert leaderboard.json()["records"] == []


def test_question_audio_failure_is_written_to_persistent_log(tmp_path, monkeypatch):
    api_module = importlib.import_module("birdquiz.api.app")
    log_path = tmp_path / "logs" / "birdquiz.log"
    monkeypatch.setattr(api_module, "AUDIO_ERROR_LOG_PATH", log_path)
    app = isolated_app(tmp_path)

    with TestClient(app) as client:
        response = client.post("/api/client-errors/audio", json={
            "screen": "challenge",
            "question_id": "challenge-004",
            "session_id": "missing-session",
            "reason": "load_error",
        })

    assert response.status_code == 200
    assert response.json()["accepted"] is True
    log_entry = log_path.read_text(encoding="utf-8")
    assert "ERROR audio_unavailable screen=challenge" in log_entry
    assert "question_id=challenge-004 reason=load_error" in log_entry


def test_unknown_field_and_nickname_validation(tmp_path):
    app = isolated_app(tmp_path)
    with TestClient(app) as client:
        invalid = client.post("/api/nicknames/validate", json={"nickname": "ABC"})
        assert invalid.status_code == 400
        assert invalid.json()["error"]["code"] == "INVALID_NICKNAME_FORMAT"

        unknown = client.post("/api/nicknames/validate", json={"nickname": "peter", "extra": True})
        assert unknown.status_code == 400
        assert unknown.json()["error"]["code"] == "INVALID_REQUEST"


def test_challenge_start_answer_and_finish(tmp_path, admin_pin_env):
    app = isolated_app(tmp_path)
    with TestClient(app) as client:
        client.post("/api/admin/login", json={"pin": admin_pin_env})
        enabled = client.post("/api/admin/challenge/availability", json={
            "enabled": True,
            "pin": admin_pin_env,
        })
        assert enabled.status_code == 200
        started = client.post("/api/challenges/start", json={"nickname": "peter", "language": "en"})
        assert started.status_code == 200
        challenge_id = started.json()["challenge_id"]

        challenge = app.state.challenges[challenge_id]
        first_locale = challenge.questions[challenge.current_index]["translations"]["en"]
        challenge.question_started_ns -= 11_000_000_000
        timed_out = client.post("/api/challenges/no-answer", json={
            "challenge_id": challenge_id,
            "question_id": "challenge-001",
        })
        assert timed_out.status_code == 200
        assert timed_out.json()["correct_index"] == first_locale["answers"].index(
            first_locale["correct_answer"]
        )

        answers = [
            ("challenge-002", 3),
            ("challenge-003", 3),
            ("challenge-004", 3),
        ]
        for question_id, selected_index in answers:
            if question_id == "challenge-004":
                timer_started = client.post("/api/challenges/timer/start", json={
                    "challenge_id": challenge_id,
                    "question_id": question_id,
                })
                assert timer_started.status_code == 200
                assert timer_started.json()["timer_started"] is True
                repeated = client.post("/api/challenges/timer/start", json={
                    "challenge_id": challenge_id,
                    "question_id": question_id,
                })
                assert repeated.status_code == 200
                assert repeated.json()["timer_started"] is False

            challenge = app.state.challenges[challenge_id]
            locale = challenge.questions[challenge.current_index]["translations"]["en"]
            answered = client.post("/api/challenges/answer", json={
                "challenge_id": challenge_id,
                "question_id": question_id,
                "selected_index": selected_index,
            })
            assert answered.status_code == 200
            assert answered.json()["correct_index"] == locale["answers"].index(
                locale["correct_answer"]
            )

        finished = client.post("/api/challenges/finish", json={"challenge_id": challenge_id})
        assert finished.status_code == 200
        assert finished.json()["total_correct"] == 3
        assert finished.json()["total_score"] <= 4000


def test_challenge_event_log_keeps_partial_session_when_admin_stops(tmp_path, admin_pin_env):
    app = isolated_app(tmp_path)
    with TestClient(app) as client:
        client.post("/api/admin/login", json={"pin": admin_pin_env})
        enabled = client.post("/api/admin/challenge/availability", json={
            "enabled": True,
            "pin": admin_pin_env,
        })
        assert enabled.status_code == 200

        started = client.post("/api/challenges/start", json={
            "nickname": "peter",
            "language": "en",
        })
        assert started.status_code == 200
        challenge_id = started.json()["challenge_id"]
        challenge = app.state.challenges[challenge_id]
        question = challenge.questions[challenge.current_index]
        events_path = tmp_path / "challenge_events.jsonl"
        events = [json.loads(line) for line in events_path.read_text(encoding="utf-8").splitlines()]
        assert len(events) == 1
        assert events[0]["event_type"] == "session_snapshot"
        assert events[0]["nickname"] == "peter"
        assert events[0]["per_question"] == []

        rejected = client.post("/api/challenges/answer", json={
            "challenge_id": challenge_id,
            "question_id": "not-the-active-question",
            "selected_index": 0,
        })
        assert rejected.status_code == 400
        assert len(events_path.read_text(encoding="utf-8").splitlines()) == 1

        challenge.question_started_ns = time.monotonic_ns() - 1_000_000
        answered = client.post("/api/challenges/answer", json={
            "challenge_id": challenge_id,
            "question_id": question["id"],
            "selected_index": 0,
        })
        assert answered.status_code == 200

        stopped = client.post("/api/admin/challenge/stop", json={
            "confirm": True,
            "challenge_id": challenge_id,
        })
        assert stopped.status_code == 200

    events = [json.loads(line) for line in events_path.read_text(encoding="utf-8").splitlines()]
    assert [event["event_type"] for event in events] == [
        "session_snapshot",
        "answer",
        "session_snapshot",
        "session_snapshot",
    ]
    answer_event = events[1]
    assert answer_event["challenge_id"] == challenge_id
    assert answer_event["nickname"] == "peter"
    assert answer_event["question_id"] == question["id"]
    assert answer_event["answer_id"] == 0
    assert answer_event["answered"] is True
    assert isinstance(answer_event["correct"], bool)

    snapshot = events[-1]
    assert snapshot["status"] == "interrupted"
    assert snapshot["termination_reason"] == "admin_stop"
    assert snapshot["nickname"] == "peter"
    assert snapshot["questions_answered"] == 1
    assert snapshot["per_question"][0]["question_id"] == question["id"]
    assert_simplified_challenge_event(snapshot)
    assert_simplified_challenge_event(answer_event)


def test_challenge_event_log_marks_completed_session(tmp_path, admin_pin_env):
    app = isolated_app(tmp_path)
    with TestClient(app) as client:
        client.post("/api/admin/login", json={"pin": admin_pin_env})
        enabled = client.post("/api/admin/challenge/availability", json={
            "enabled": True,
            "pin": admin_pin_env,
        })
        assert enabled.status_code == 200

        started = client.post("/api/challenges/start", json={
            "nickname": "peter",
            "language": "de",
        })
        challenge_id = started.json()["challenge_id"]
        challenge = app.state.challenges[challenge_id]
        for _ in challenge.questions:
            question = challenge.questions[challenge.current_index]
            challenge.question_started_ns = time.monotonic_ns() - 1_000_000
            answered = client.post("/api/challenges/answer", json={
                "challenge_id": challenge_id,
                "question_id": question["id"],
                "selected_index": 0,
            })
            assert answered.status_code == 200

        finished = client.post("/api/challenges/finish", json={"challenge_id": challenge_id})
        assert finished.status_code == 200

    events = [
        json.loads(line)
        for line in (tmp_path / "challenge_events.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    snapshot = events[-1]
    assert snapshot["event_type"] == "session_snapshot"
    assert snapshot["status"] == "completed"
    assert snapshot["termination_reason"] == "completed"
    assert snapshot["nickname"] == "peter"
    assert snapshot["questions_answered"] == len(snapshot["per_question"])
    assert_simplified_challenge_event(snapshot)


def assert_simplified_challenge_event(event):
    removed_fields = {
        "schema_version",
        "run_id",
        "language",
        "started_at_utc",
        "finished_at_utc",
        "questions_total",
        "total_correct",
        "total_score",
        "prompt",
        "answer_choices",
        "elapsed_ms",
        "score",
    }
    assert removed_fields.isdisjoint(event)
    for answer in event.get("per_question", []):
        assert removed_fields.isdisjoint(answer)


def test_challenge_event_log_records_audio_failure_interruption(tmp_path, admin_pin_env):
    app = isolated_app(tmp_path)
    with TestClient(app) as client:
        client.post("/api/admin/login", json={"pin": admin_pin_env})
        client.post("/api/admin/challenge/availability", json={
            "enabled": True,
            "pin": admin_pin_env,
        })
        started = client.post("/api/challenges/start", json={
            "nickname": "peter",
            "language": "en",
        })
        challenge_id = started.json()["challenge_id"]
        question_id = app.state.challenges[challenge_id].questions[0]["id"]
        failed = client.post("/api/client-errors/audio", json={
            "screen": "challenge",
            "question_id": question_id,
            "session_id": challenge_id,
            "reason": "load_error",
        })
        assert failed.status_code == 200

    events = [
        json.loads(line)
        for line in (tmp_path / "challenge_events.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    snapshot = events[-1]
    assert snapshot["status"] == "interrupted"
    assert snapshot["termination_reason"] == "audio_unavailable"
    assert snapshot["questions_answered"] == 0
    assert snapshot["nickname"] == "peter"
    assert_simplified_challenge_event(snapshot)


def test_challenge_event_log_snapshots_session_on_server_shutdown(tmp_path, admin_pin_env):
    app = isolated_app(tmp_path)
    with TestClient(app) as client:
        client.post("/api/admin/login", json={"pin": admin_pin_env})
        client.post("/api/admin/challenge/availability", json={
            "enabled": True,
            "pin": admin_pin_env,
        })
        started = client.post("/api/challenges/start", json={
            "nickname": "peter",
            "language": "en",
        })
        assert started.status_code == 200

    events = [
        json.loads(line)
        for line in (tmp_path / "challenge_events.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    assert events[-1]["status"] == "interrupted"
    assert events[-1]["termination_reason"] == "server_shutdown"
    assert events[-1]["questions_answered"] == 0
    assert events[-1]["nickname"] == "peter"
    assert_simplified_challenge_event(events[-1])


def test_freeplay_reentry_advances_completed_question_without_persistence(tmp_path, monkeypatch):
    app = isolated_app(tmp_path)
    monkeypatch.setattr("birdquiz.domain.freeplay.random.shuffle", lambda deck: None)
    with TestClient(app) as client:
        started = client.post("/api/freeplay/start", json={"language": "en"})
        assert started.status_code == 200
        start_data = started.json()
        assert start_data["status"] == "question_active"
        assert "correct_answer" not in start_data["question"]
        freeplay_id = start_data["freeplay_id"]
        session = app.state.freeplay_session
        question = session.current_question
        locale = question["translations"]["en"]
        correct_index = locale["answers"].index(locale["correct_answer"])
        if question["media"]:
            timer = client.post("/api/freeplay/timer/start", json={
                "freeplay_id": freeplay_id,
                "question_id": question["id"],
            })
            assert timer.status_code == 200

        answered = client.post("/api/freeplay/answer", json={
            "freeplay_id": freeplay_id,
            "question_id": question["id"],
            "selected_index": correct_index,
        })
        assert answered.status_code == 200
        assert answered.json()["is_correct"] is True
        assert answered.json()["correct_index"] == correct_index
        assert answered.json()["correct_answer"] == locale["correct_answer"]
        assert "awarded_score" not in answered.json()

        resumed = client.post("/api/freeplay/start", json={"language": "en"})
        assert resumed.status_code == 200
        assert resumed.json()["status"] == "question_active"
        assert resumed.json()["question"]["id"] != question["id"]

        # Repeated start while the next question is active must resume it, not skip it.
        repeated_start = client.post("/api/freeplay/start", json={"language": "en"})
        assert repeated_start.json()["question"]["id"] == resumed.json()["question"]["id"]

        assert client.get("/api/leaderboard/local").json()["records"] == []
        assert app.state.database.connection.execute("SELECT COUNT(*) FROM challenge_runs").fetchone()[0] == 0
        assert app.state.database.connection.execute("SELECT COUNT(*) FROM upload_queue").fetchone()[0] == 0


def test_freeplay_event_log_records_only_accepted_answers(tmp_path, monkeypatch):
    app = isolated_app(tmp_path)
    monkeypatch.setattr("birdquiz.domain.freeplay.random.shuffle", lambda deck: None)
    with TestClient(app) as client:
        started = client.post("/api/freeplay/start", json={"language": "en"})
        session = app.state.freeplay_session
        question = session.current_question
        locale = question["translations"]["en"]
        correct_index = locale["answers"].index(locale["correct_answer"])
        selected_index = (correct_index + 1) % len(locale["answers"])
        if question["media"]:
            client.post("/api/freeplay/timer/start", json={
                "freeplay_id": started.json()["freeplay_id"],
                "question_id": question["id"],
            })

        rejected = client.post("/api/freeplay/answer", json={
            "freeplay_id": started.json()["freeplay_id"],
            "question_id": "not-the-active-question",
            "selected_index": selected_index,
        })
        assert rejected.status_code == 400
        assert not (tmp_path / "freeplay_events.jsonl").exists()

        accepted = client.post("/api/freeplay/answer", json={
            "freeplay_id": started.json()["freeplay_id"],
            "question_id": question["id"],
            "selected_index": selected_index,
        })
        assert accepted.status_code == 200

    events = [
        json.loads(line)
        for line in (tmp_path / "freeplay_events.jsonl").read_text(encoding="utf-8").splitlines()
    ]
    assert len(events) == 1
    event = events[0]
    assert event["schema_version"] == 1
    assert event["timestamp_utc"].endswith("+00:00")
    assert event["freeplay_id"] == started.json()["freeplay_id"]
    assert event["question_id"] == question["id"]
    assert event["language"] == "en"
    assert event["answer_id"] == selected_index
    assert event["answer_text"] == locale["answers"][selected_index]
    assert event["correct"] is False
    assert event["correct_answer_id"] == correct_index
    assert event["correct_answer"] == locale["correct_answer"]


def test_freeplay_timeout_event_has_null_correctness(tmp_path, monkeypatch):
    app = isolated_app(tmp_path)
    audio_index = next(
        index
        for index, question in enumerate(app.state.freeplay_questions)
        if question["media"] and question["media"]["type"] == "audio"
    )
    deck_order = [audio_index] + [
        index for index in range(len(app.state.freeplay_questions)) if index != audio_index
    ]
    monkeypatch.setattr(
        "birdquiz.domain.freeplay.random.shuffle",
        lambda deck: deck.__setitem__(slice(None), deck_order),
    )
    with TestClient(app) as client:
        started = client.post("/api/freeplay/start", json={"language": "en"})
        session = app.state.freeplay_session
        question = session.current_question
        freeplay_id = started.json()["freeplay_id"]
        timer = client.post("/api/freeplay/timer/start", json={
            "freeplay_id": freeplay_id,
            "question_id": question["id"],
        })
        assert timer.status_code == 200

        rejected = client.post("/api/freeplay/no-answer", json={
            "freeplay_id": freeplay_id,
            "question_id": question["id"],
        })
        assert rejected.status_code == 409
        assert not (tmp_path / "freeplay_events.jsonl").exists()

        session.question_started_ns -= 13_000_000_000
        accepted = client.post("/api/freeplay/no-answer", json={
            "freeplay_id": freeplay_id,
            "question_id": question["id"],
        })
        assert accepted.status_code == 200

    event = json.loads((tmp_path / "freeplay_events.jsonl").read_text(encoding="utf-8"))
    assert event["freeplay_id"] == freeplay_id
    assert event["question_id"] == question["id"]
    assert event["answer_id"] is None
    assert event["answer_text"] is None
    assert event["correct"] is None
    assert event["correct_answer_id"] == accepted.json()["correct_index"]


def test_freeplay_timeout_and_audio_timer(tmp_path, monkeypatch):
    app = isolated_app(tmp_path)
    monkeypatch.setattr(
        "birdquiz.domain.freeplay.random.shuffle",
        lambda deck: deck.__setitem__(slice(None), [3, 0, 1, 2]),
    )
    with TestClient(app) as client:
        started = client.post("/api/freeplay/start", json={"language": "de"})
        freeplay_id = started.json()["freeplay_id"]
        question = started.json()["question"]
        session = app.state.freeplay_session
        assert question["media"]["type"] == "audio"

        timer = client.post("/api/freeplay/timer/start", json={
            "freeplay_id": freeplay_id,
            "question_id": question["id"],
        })
        assert timer.status_code == 200
        assert timer.json()["timer_started"] is True
        repeated = client.post("/api/freeplay/timer/start", json={
            "freeplay_id": freeplay_id,
            "question_id": question["id"],
        })
        assert repeated.json()["timer_started"] is False

        early = client.post("/api/freeplay/no-answer", json={
            "freeplay_id": freeplay_id,
            "question_id": question["id"],
        })
        assert early.status_code == 409
        assert early.json()["error"]["code"] == "QUESTION_TIME_NOT_EXPIRED"

        app.state.freeplay_session.question_started_ns -= 13_000_000_000
        expired = client.post("/api/freeplay/no-answer", json={
            "freeplay_id": freeplay_id,
            "question_id": question["id"],
        })
        assert expired.status_code == 200
        assert expired.json()["answered"] is False
        correct_index = session.current_question["translations"]["de"]["answers"].index(
            session.current_question["translations"]["de"]["correct_answer"]
        )
        assert expired.json()["correct_index"] == correct_index
        assert expired.json()["correct_answer"] == "Stockente"

        reentered = client.post("/api/freeplay/start", json={"language": "de"})
        assert reentered.status_code == 200
        assert reentered.json()["status"] == "question_active"
        assert reentered.json()["question"]["id"] == "freeplay-001"


def test_admin_pin_login_sessions_and_logout(tmp_path, admin_pin_env):
    app = isolated_app(tmp_path)
    with TestClient(app) as client:
        denied = client.post("/api/admin/challenge/start")
        assert denied.status_code == 401

        wrong_pin = f"{(int(admin_pin_env) + 1) % 10_000:04d}"
        bad = client.post("/api/admin/login", json={"pin": wrong_pin})
        assert bad.status_code == 401

        good = client.post("/api/admin/login", json={"pin": admin_pin_env})
        assert good.status_code == 200
        assert good.headers.get("set-cookie")

        started = client.post("/api/admin/challenge/start")
        assert started.status_code == 200

        logout = client.post("/api/admin/logout")
        assert logout.status_code == 200


def test_challenge_availability_requires_admin_session_and_fresh_pin(tmp_path, admin_pin_env):
    app = isolated_app(tmp_path)
    with TestClient(app) as client:
        disabled_start = client.post("/api/challenges/start", json={
            "nickname": "peter",
            "language": "en",
        })
        assert disabled_start.status_code == 403
        assert disabled_start.json()["error"]["code"] == "CHALLENGE_NOT_ACTIVE"

        # Freeplay stays available while the Challenge tournament is disabled.
        freeplay = client.post("/api/freeplay/start", json={"language": "en"})
        assert freeplay.status_code == 200

        unauthorized = client.post("/api/admin/challenge/availability", json={
            "enabled": True,
            "pin": admin_pin_env,
        })
        assert unauthorized.status_code == 401

        assert client.post("/api/admin/login", json={"pin": admin_pin_env}).status_code == 200
        wrong_pin = f"{(int(admin_pin_env) + 1) % 10_000:04d}"
        bad_pin = client.post("/api/admin/challenge/availability", json={
            "enabled": True,
            "pin": wrong_pin,
        })
        assert bad_pin.status_code == 401
        assert client.get("/api/config").json()["challenge_enabled"] is False

        current = client.get("/api/admin/challenge/availability")
        assert current.status_code == 200
        assert current.json()["enabled"] is False

        enabled = client.post("/api/admin/challenge/availability", json={
            "enabled": True,
            "pin": admin_pin_env,
        })
        assert enabled.status_code == 200
        assert enabled.json()["enabled"] is True
        assert client.get("/api/config").json()["challenge_enabled"] is True

        disabled = client.post("/api/admin/challenge/availability", json={
            "enabled": False,
            "pin": admin_pin_env,
        })
        assert disabled.status_code == 200
        assert disabled.json()["enabled"] is False
        assert client.get("/api/config").json()["challenge_enabled"] is False


def test_challenge_availability_rejects_bad_pin_requests_and_rate_limits(tmp_path, admin_pin_env):
    app = isolated_app(tmp_path)
    with TestClient(app) as client:
        client.post("/api/admin/login", json={"pin": admin_pin_env})
        wrong_pin = f"{(int(admin_pin_env) + 1) % 10_000:04d}"
        for _ in range(5):
            response = client.post("/api/admin/challenge/availability", json={
                "enabled": True,
            "pin": wrong_pin,
            })
            assert response.status_code == 401

        limited = client.post("/api/admin/challenge/availability", json={
            "enabled": True,
            "pin": admin_pin_env,
        })
        assert limited.status_code == 429

        malformed = client.post("/api/admin/challenge/availability", json={
            "enabled": True,
            "pin": "123",
        })
        assert malformed.status_code == 400


def test_admin_can_stop_active_challenge_session(tmp_path, admin_pin_env):
    app = isolated_app(tmp_path)
    with TestClient(app) as client:
        client.post("/api/admin/login", json={"pin": admin_pin_env})
        enabled = client.post("/api/admin/challenge/availability", json={
            "enabled": True,
            "pin": admin_pin_env,
        })
        assert enabled.status_code == 200

        started = client.post("/api/challenges/start", json={
            "nickname": "peter",
            "language": "en",
        })
        challenge_id = started.json()["challenge_id"]
        assert challenge_id in app.state.challenges

        stopped = client.post("/api/admin/challenge/stop", json={
            "confirm": True,
            "challenge_id": challenge_id,
        })
        assert stopped.status_code == 200
        assert stopped.json()["challenge_id"] == challenge_id
        assert challenge_id not in app.state.challenges
        assert client.get("/api/config").json()["challenge_enabled"] is True

        not_found = client.post("/api/admin/challenge/stop", json={
            "confirm": True,
            "challenge_id": challenge_id,
        })
        assert not_found.status_code == 404
        assert not_found.json()["error"]["code"] == "ACTIVE_CHALLENGE_NOT_FOUND"
