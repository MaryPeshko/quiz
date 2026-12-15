from birdquiz.persistence.database import Database
from birdquiz.persistence.repository import LeaderboardRepository


def test_sqlite_schema_and_run_persistence(tmp_path):
    database = Database(tmp_path / "test.sqlite3")
    repository = LeaderboardRepository(database, tmp_path / "leaderboard.csv")
    payload = {
        "run_id": "11111111-1111-4111-8111-111111111111",
        "device_id": "test-device",
        "nickname": "peter",
        "started_at_utc": "2026-12-01T10:00:00+00:00",
        "finished_at_utc": "2026-12-01T10:01:00+00:00",
        "mode": "challenge",
        "total_score": 3000,
        "total_correct": 3,
        "questions_total": 4,
        "per_question": [],
    }
    repository.save_run(payload)
    assert repository.nickname_used("peter")
    assert repository.top_10()[0]["nickname"] == "peter"
    assert (tmp_path / "leaderboard.csv").exists()
    try:
        repository.save_run(payload)
    except ValueError:
        pass
    else:
        raise AssertionError("Duplicate nickname was accepted")
    database.close()


def test_challenge_availability_defaults_off_and_persists(tmp_path):
    database_path = tmp_path / "settings.sqlite3"
    database = Database(database_path)
    repository = LeaderboardRepository(database, tmp_path / "leaderboard.csv")
    assert repository.challenge_enabled() is False
    repository.set_challenge_enabled(True)
    assert repository.challenge_enabled() is True
    database.close()

    reopened = Database(database_path)
    reopened_repository = LeaderboardRepository(reopened, tmp_path / "leaderboard.csv")
    assert reopened_repository.challenge_enabled() is True
    reopened.close()
