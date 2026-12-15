from fastapi.testclient import TestClient

from birdquiz.api.app import create_app
from birdquiz.config import Settings


def isolated_app(tmp_path):
    return create_app(Settings(
        app_env="development",
        birdquiz_database_path=str(tmp_path / "test.sqlite3"),
        birdquiz_csv_path=str(tmp_path / "leaderboard.csv"),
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

        leaderboard = client.get("/api/leaderboard/local")
        assert leaderboard.status_code == 200
        assert leaderboard.json()["records"] == []


def test_unknown_field_and_nickname_validation(tmp_path):
    app = isolated_app(tmp_path)
    with TestClient(app) as client:
        invalid = client.post("/api/nicknames/validate", json={"nickname": "ABC"})
        assert invalid.status_code == 400
        assert invalid.json()["error"]["code"] == "INVALID_NICKNAME_FORMAT"

        unknown = client.post("/api/nicknames/validate", json={"nickname": "peter", "extra": True})
        assert unknown.status_code == 400
        assert unknown.json()["error"]["code"] == "INVALID_REQUEST"


def test_challenge_start_answer_and_finish(tmp_path):
    app = isolated_app(tmp_path)
    with TestClient(app) as client:
        started = client.post("/api/challenges/start", json={"nickname": "peter", "language": "en"})
        assert started.status_code == 200
        challenge_id = started.json()["challenge_id"]

        answers = [
            ("challenge-001", 3),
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

            answered = client.post("/api/challenges/answer", json={
                "challenge_id": challenge_id,
                "question_id": question_id,
                "selected_index": selected_index,
            })
            assert answered.status_code == 200

        finished = client.post("/api/challenges/finish", json={"challenge_id": challenge_id})
        assert finished.status_code == 200
        assert finished.json()["total_correct"] == 4
        assert finished.json()["total_score"] <= 4000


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
        assert expired.json()["correct_answer"] == "Stockente"

        reentered = client.post("/api/freeplay/start", json={"language": "de"})
        assert reentered.status_code == 200
        assert reentered.json()["status"] == "question_active"
        assert reentered.json()["question"]["id"] == "freeplay-001"


def test_admin_pin_login_sessions_and_logout(tmp_path):
    app = isolated_app(tmp_path)
    with TestClient(app) as client:
        denied = client.post("/api/admin/challenge/start")
        assert denied.status_code == 401

        bad = client.post("/api/admin/login", json={"pin": "0000"})
        assert bad.status_code == 401

        good = client.post("/api/admin/login", json={"pin": "0801"})
        assert good.status_code == 200
        assert good.headers.get("set-cookie")

        started = client.post("/api/admin/challenge/start")
        assert started.status_code == 200

        logout = client.post("/api/admin/logout")
        assert logout.status_code == 200
