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
