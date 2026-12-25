# Bird Quiz Local API

The local API is the contract between the React kiosk UI and the Python FastAPI backend on the Raspberry Pi.

- Bind the server to `127.0.0.1` only.
- The React UI must use same-origin URLs under `/api/*`.
- React sends input events and answer selections.
- Python owns question timers, correctness, question selection, challenge lifecycle, run persistence, and nickname uniqueness. Freeplay has no scoring; its question/session state is transient and held in memory.
- React must not compute scores or elapsed times.
- No Cloud or browser data is authoritative for Challenge scoring.

FastAPI generates interactive OpenAPI documentation at `/docs` and the machine-readable contract at `/api/openapi.json`.

## Common rules

### Content type

JSON requests and responses use `application/json`.

### Unknown fields

Unknown JSON fields are rejected.

### Request size

The maximum request body size is 64 KiB.

### Error response

All validation and API failures use:

```json
{
  "accepted": false,
  "error": {
    "code": "NICKNAME_ALREADY_USED",
    "message": "Nickname is already used"
  }
}
```

`message` is intended for logs and operator diagnostics. UI labels may use the stable `code` or a translated local label.

### Common status codes

| Status | Meaning |
|---|---|
| `200` | Request accepted |
| `400` | Invalid JSON or validation failure |
| `404` | Resource or active challenge not found |
| `409` | State conflict, such as a nickname already used |
| `429` | Local rate limit exceeded |
| `503` | Service unavailable during startup or persistence failure |

If Freeplay question data is missing, empty, malformed, or invalid, the API still starts and logs a warning. Every `/api/freeplay/*` endpoint responds with `503 FREEPLAY_UNAVAILABLE` and a message directing the operator to `data/freeplay_questions.json`. Challenge endpoints remain available.

### Security headers

Every response includes:

```text
Content-Security-Policy: default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; media-src 'self'; connect-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'
X-Content-Type-Options: nosniff
Referrer-Policy: no-referrer
```

## 1. Health

### `GET /api/health`

Returns local runtime readiness.

Response `200`:

```json
{
  "status": "ok",
  "challenge_questions_loaded": 4,
  "database_ready": true
}
```

## 2. Local configuration

### `GET /api/config`

Returns display configuration that React may use.

Response `200`:

```json
{
  "default_language": "en",
  "challenge_enabled": false,
  "challenge_question_count": 4,
  "challenge_max_score": 4000,
  "image_limit_ms": 10000,
  "audio_limit_ms": 12000,
  "result_auto_return_ms": 10000
}
```

## 3. Challenge questions

### `GET /api/questions/challenge?language=en`

Loads the authoritative Challenge questions from `data/challenge_questions.json`.

Parameters:

| Name | Required | Values | Description |
|---|---|---|---|
| `language` | No | `en`, `de` | Locale to render; defaults to `en` |

Response `200`:

```json
{
  "language": "en",
  "questions": [
    {
      "id": "challenge-001",
      "position": 1,
      "difficulty": "easy",
      "media": null,
      "image": "assets/challenge/00greattit.jpg",
      "prompt": "Which bird is shown?",
      "answers": [
        "House Sparrow",
        "Pheasant",
        "Long-eared owl",
        "Great Tit"
      ]
    }
  ]
}
```

The response deliberately excludes `correct_answer`. Correct answers remain in the Python backend.

## Freeplay

Freeplay uses `data/freeplay_questions.json`. Its question IDs use the `freeplay-NNN` form (for example, `freeplay-001`), separate from Challenge IDs. Its question images and audio files are stored under `assets/freeplay/`. It has a separate randomized question deck and does not change Challenge question order or state.

The backend holds one transient Freeplay session in memory. It selects questions randomly without replacement until the pool is exhausted, then shuffles a new cycle. Returning to the start screen does not discard the session; entering Freeplay again resumes the deck. Any question already answered or timed out counts as passed: if its feedback choice was abandoned by returning to the start screen or by the 15-second inactivity timeout, the next Freeplay start advances to the following question. A process restart may discard the session and create a new one on the next entry.

Freeplay never writes a run, score, nickname, leaderboard record, upload queue item, or session/timing data to SQLite. Freeplay and Challenge answer/no-answer responses return the correct option index for post-submission feedback. Challenge question payloads continue to withhold correct answers before a terminal answer event.

Question timing uses the same authoritative backend monotonic clock and limits as Challenge: 10,000 ms for images, and 12,000 ms for audio. The backend starts an image timer when the question is issued. For audio, React starts playback and calls the Freeplay timer-start endpoint only after successful playback; the backend starts the timer then. Replay does not restart it. React displays the countdown and submits the answer or no-answer event; the backend validates elapsed time and determines correctness.

After answer or timeout, Freeplay returns correctness and the localized correct answer, with no score. React shows the feedback and offers B1 `New question` or B2 `Back to startscreen`. React starts a 15-second inactivity countdown when feedback/choices are shown. If no choice is made, it returns to the start screen without discarding the backend session. Choosing `New question` requests another question immediately. If the player re-enters Freeplay while that choice is pending, `/api/freeplay/start` advances to and returns the next question instead of restoring old feedback.

### `POST /api/freeplay/start`

Creates a Freeplay session if none exists, otherwise resumes the in-memory session. If the previous question is completed and its feedback choice was abandoned, this call advances to the next question. The request language is `en` or `de` and defaults to `en`.

Request:

```json
{
  "language": "en"
}
```

For a new session or an active question, the response contains the active question:

```json
{
  "accepted": true,
  "freeplay_id": "4e6f0b52-2130-4b6a-9477-637af5e37731",
  "status": "question_active",
  "question": {
    "id": "freeplay-001",
    "position": 1,
    "difficulty": "easy",
    "media": null,
    "image": "assets/freeplay/00greattit.jpg",
    "prompt": "Which bird is shown?",
    "answers": ["House Sparrow", "Pheasant", "Long-eared owl", "Great Tit"]
  }
}
```

When a question is active, repeated calls return that same question and do not restart its timer. If the previous question is completed, the first call advances once and returns the next question with `status: "question_active"`.

### `POST /api/freeplay/timer/start`

Starts the backend timer for the active audio question after successful playback.

Request:

```json
{
  "freeplay_id": "4e6f0b52-2130-4b6a-9477-637af5e37731",
  "question_id": "freeplay-004"
}
```

The backend starts `time.monotonic_ns()` and uses a 12,000 ms limit. Repeated calls for the same active question are idempotent and do not restart the timer. No elapsed time is accepted from React.

Success response:

```json
{
  "accepted": true,
  "timer_started": true,
  "limit_ms": 12000
}
```

### `POST /api/freeplay/answer`

Submits one answer for the active question.

Request:

```json
{
  "freeplay_id": "4e6f0b52-2130-4b6a-9477-637af5e37731",
  "question_id": "freeplay-001",
  "selected_index": 3
}
```

`selected_index` must be an integer from `0` through `3`. The backend checks the active question, timer, and elapsed time. Each question accepts one terminal event. A correct answer submitted within the limit returns `is_correct: true`; an incorrect answer returns `false`. A late answer is rejected with `QUESTION_TIME_EXPIRED`; the UI then submits no-answer. The response includes the localized `correct_answer` for Freeplay feedback and has no score or next question.

Success response:

```json
{
  "accepted": true,
  "answered": true,
  "selected_index": 3,
  "is_correct": true,
  "correct_index": 3,
  "correct_answer": "Great Tit"
}
```

### `POST /api/freeplay/no-answer`

Submits the timeout event for the active question. The backend verifies that the question timer has started and the deadline has elapsed. An early request is rejected with `QUESTION_TIME_NOT_EXPIRED`. An unanswered question is not scored; the response provides feedback and waits for the player's next choice.

Request:

```json
{
  "freeplay_id": "4e6f0b52-2130-4b6a-9477-637af5e37731",
  "question_id": "freeplay-001"
}
```

Success response:

```json
{
  "accepted": true,
  "answered": false,
  "selected_index": null,
  "is_correct": false,
  "correct_index": 3,
  "correct_answer": "Great Tit"
}
```

### `POST /api/freeplay/next`

Selects and returns the next question after the current question has been answered or timed out. It is called for the B1 `New question` choice. The backend advances the deck once; after exhaustion it shuffles a new cycle. The first question of a cycle may match the last question of the preceding cycle. Image timing starts when the response issues the question; audio timing waits for `/timer/start`.

Request:

```json
{
  "freeplay_id": "4e6f0b52-2130-4b6a-9477-637af5e37731"
}
```

Success response:

```json
{
  "accepted": true,
  "question": {
    "id": "freeplay-002",
    "position": 2,
    "difficulty": "easy",
    "media": null,
    "image": "assets/freeplay/2WhiteStorkColorline-8x.png",
    "prompt": "Which bird is shown?",
    "answers": ["Mute swan", "Pelican", "Flamingo", "Stork"]
  }
}
```

Freeplay endpoints use the common error envelope. Relevant stable error codes include `FREEPLAY_SESSION_NOT_FOUND`, `QUESTION_NOT_ACTIVE`, `QUESTION_ALREADY_COMPLETED`, `QUESTION_TIMER_NOT_STARTED`, `QUESTION_TIME_NOT_EXPIRED`, `QUESTION_TIME_EXPIRED`, `ANSWER_OUT_OF_RANGE`, and `FREEPLAY_CHOICE_NOT_AVAILABLE`.

## 4. Nickname validation

### `POST /api/nicknames/validate`

Checks syntax and uniqueness against persisted local leaderboard records.

Request:

```json
{
  "nickname": "peter"
}
```

Rules:

- Exactly 3–6 characters.
- Lowercase ASCII letters only.
- Regex: `^[a-z]{3,6}$`.
- No trimming or character substitution.
- Must not exist in local leaderboard records.

Success `200`:

```json
{
  "accepted": true,
  "nickname": "peter"
}
```

Errors:

- `INVALID_NICKNAME_FORMAT`
- `NICKNAME_ALREADY_USED`

## 5. Start challenge

### `POST /api/challenges/start`

Starts a Challenge and creates a server-owned run session.
This endpoint returns `403 CHALLENGE_NOT_ACTIVE` while the tournament is disabled. Challenge availability is reset to `false` during every API startup and can only be changed through the PIN-protected Admin availability endpoint. The state is stored in SQLite for the current server session. Freeplay endpoints are not gated by this setting.

Request:

```json
{
  "nickname": "peter",
  "language": "en"
}
```

Response `200`:

```json
{
  "accepted": true,
  "challenge_id": "b7f5d2fd-62b7-43ef-a0bc-9a8d4dcdd7e1",
  "questions_total": 4,
  "first_question": {
    "id": "challenge-001",
    "position": 1,
    "difficulty": "easy",
    "media": null,
    "image": "assets/challenge/00greattit.jpg",
    "prompt": "Which bird is shown?",
    "answers": [
      "House Sparrow",
      "Pheasant",
      "Long-eared owl",
      "Great Tit"
    ]
  }
}
```

The backend begins the monotonic question timer when the question is shown. React does not send timer start or elapsed-time values.

For image questions, the backend begins the monotonic question timer when the question is shown.

For audio questions, React starts playback, confirms successful playback, and calls `POST /api/challenges/timer/start`. The backend then starts the monotonic timer exactly once. React starts the 12-second visual countdown at the same point. Replay does not restart the timer.

## 6. Start audio question timer

### `POST /api/challenges/timer/start`

Starts the backend timer for an active audio question after successful browser playback.

Request:

```json
{
  "challenge_id": "b7f5d2fd-62b7-43ef-a0bc-9a8d4dcdd7e1",
  "question_id": "challenge-002"
}
```

The endpoint applies only to the active audio question. The backend starts `time.monotonic_ns()` and uses `AUDIO_LIMIT_MS = 12000`. Repeated calls for the same question are idempotent and do not restart the timer. The endpoint does not accept or use elapsed time from React.

Success `200`:

```json
{
  "accepted": true,
  "timer_started": true,
  "limit_ms": 12000
}
```

## 7. Submit no-answer at timeout

### `POST /api/challenges/no-answer`

Expires the active question when the player gives no answer by the visual deadline.

Request:

```json
{
  "challenge_id": "b7f5d2fd-62b7-43ef-a0bc-9a8d4dcdd7e1",
  "question_id": "challenge-001"
}
```

Rules:

- React calls this exactly at the question deadline.
- Image questions use a 10-second deadline from question display.
- Audio questions use a 12-second deadline starting only after successful playback and `POST /api/challenges/timer/start` success.
- Unanswered questions are scored as `0`.

Response `200`:

```json
{
  "accepted": true,
  "awarded_score": 0,
  "correct_index": 3,
  "next_question": {
    "id": "challenge-002",
    "position": 2,
    "difficulty": "easy",
    "media": null,
    "image": "assets/challenge/00greattit.jpg",
    "prompt": "Which bird is shown?",
    "answers": [
      "Mute swan",
      "Great White pelican",
      "Greater Flamingo",
      "Stork"
    ]
  }
}
```

For the final question, `next_question` is `null`.

Errors:

- `ACTIVE_CHALLENGE_NOT_FOUND`
- `QUESTION_NOT_ACTIVE`
- `QUESTION_TIMER_NOT_STARTED`

## 8. Submit answer

### `POST /api/challenges/answer`

Submits one answer selection.

Request:

```json
{
  "challenge_id": "b7f5d2fd-62b7-43ef-a0bc-9a8d4dcdd7e1",
  "question_id": "challenge-001",
  "selected_index": 3
}
```

The backend calculates correctness, elapsed monotonic time, and awarded score.

Rules:

- `selected_index` must be an integer from `0` through `3`.
- Each question may be answered once.
- `question_id` must match the active question.

Response `200`:

```json
{
  "accepted": true,
  "is_correct": true,
  "correct_index": 3,
  "awarded_score": 920,
  "next_question": {
    "id": "challenge-002",
    "position": 2,
    "difficulty": "easy",
    "media": null,
    "image": "assets/challenge/00greattit.jpg",
    "prompt": "Which bird is shown?",
    "answers": [
      "Mute swan",
      "Great White pelican",
      "Greater Flamingo",
      "Stork"
    ]
  }
}
```

For the final question, `next_question` is `null`.

`correct_index` identifies the correct option in the active question's localized `answers` array. It is exposed only after the answer has been accepted.

Errors:

- `ACTIVE_CHALLENGE_NOT_FOUND`
- `QUESTION_NOT_ACTIVE`
- `ANSWER_ALREADY_SUBMITTED`
- `ANSWER_OUT_OF_RANGE`

## 9. Finish challenge

### `POST /api/challenges/finish`

Completes a challenge and persists the run locally before attempting upload.

Request:

```json
{
  "challenge_id": "b7f5d2fd-62b7-43ef-a0bc-9a8d4dcdd7e1"
}
```

Response `200`:

```json
{
  "accepted": true,
  "run_id": "3d1fd6a0-44ad-4c7c-8b35-4ff0b111ea4e",
  "nickname": "peter",
  "total_score": 3475,
  "total_correct": 4,
  "questions_total": 4,
  "placement": 3,
  "top_10": [
    {
      "nickname": "lina",
      "total_score": 3650,
      "finished_at_utc": "2026-12-01T12:00:00Z"
    }
  ]
}
```

The local result remains available even if the upload fails.

The server generates:

- `run_id` as UUIDv4.
- `started_at_utc` and `finished_at_utc` in UTC ISO 8601 format.
- `device_id` from runtime configuration.
- `per_question` records from backend state.

## 10. Local leaderboard

### `GET /api/leaderboard/local`

Returns only the top 10 local challenge records.

Response `200`:

```json
{
  "records": [
    {
      "nickname": "lina",
      "total_score": 3650,
      "finished_at_utc": "2026-12-01T12:00:00Z"
    }
  ]
}
```

## 11. Admin authentication

The server listens only on `127.0.0.1`. `/api/admin/*` is unavailable outside the device loopback interface.

The backend stores the configured 4-digit PIN in `/etc/birdquiz/env` as:

```text
BIRDQUIZ_ADMIN_PIN
```

The PIN file must have mode `0600` and must never be returned or logged.

### `POST /api/admin/login`

Request:

```json
{
  "pin": "2222"
}
```

Success `200`:

```json
{
  "accepted": true,
  "session_expires_at_utc": "2026-12-01T12:15:00Z"
}
```

The success response sets an HTTP-only, same-site session cookie. The PIN is not returned.

Failure `401`:

```json
{
  "accepted": false,
  "error": {
    "code": "INVALID_ADMIN_PIN",
    "message": "Invalid PIN"
  }
}
```

Failed attempts are rate-limited and recorded in the admin log.

### `GET /api/admin/challenge/availability`

Returns the current Challenge availability for the current server session. It is reset to disabled at every API startup. Requires an active admin session.

Response `200`:

```json
{
  "accepted": true,
  "enabled": false
}
```

### `POST /api/admin/challenge/availability`

Enables or disables the tournament. Requires both an active admin session and a fresh correct PIN for each state change. The kiosk opens the Admin panel by holding M for three seconds from the start screen; players cannot enable Challenge from the player flow.

Request:

```json
{
  "enabled": true,
  "pin": "2222"
}
```

Response `200`:

```json
{
  "accepted": true,
  "enabled": true
}
```

Wrong PIN returns `401 INVALID_ADMIN_PIN`; repeated failures are rate-limited with `429 ADMIN_LOGIN_RATE_LIMITED`. The PIN is never logged or persisted. The public `/api/config` response includes `challenge_enabled`; the backend still enforces the setting on `POST /api/challenges/start`.

### `POST /api/admin/challenge/stop`

Stops the specified active Challenge session after server-side confirmation. This ends that run without saving a leaderboard result and does not change tournament availability; use `/api/admin/challenge/availability` to prevent new runs from starting.

Request:

```json
{
  "confirm": true,
  "challenge_id": "b7f5d2fd-62b7-43ef-a0bc-9a8d4dcdd7e1"
}
```

Response `200`:

```json
{
  "accepted": true,
  "status": "challenge_stopped",
  "challenge_id": "b7f5d2fd-62b7-43ef-a0bc-9a8d4dcdd7e1"
}
```

Requires an active admin session. Returns `404 ACTIVE_CHALLENGE_NOT_FOUND` if that session is no longer active.

### `POST /api/admin/logout`

Invalidates the current admin session.

Response `200`:

```json
{
  "accepted": true
}
```

## 12. Scoring contract

For a selected answer:

- Wrong, missing, or answer after the limit: `0`.
- Correct and within the limit: `max(50, 1000 - floor(1000 * max(0, elapsed_ms - 1500) / (limit_ms - 1500)))`.
- Image limit: `10000 ms`.
- Audio limit: `12000 ms`.
- Total score: sum of awarded question scores.
- Maximum score: `questions_total * 1000`.

All timer measurements use Python `time.monotonic_ns()` converted to integer elapsed milliseconds.

## 13. Cloud challenge-run payload

The local API is distinct from the future Cloud ingest API. The upload worker creates the signed Cloud payload from this backend-owned run record:

```json
{
  "run_id": "3d1fd6a0-44ad-4c7c-8b35-4ff0b111ea4e",
  "device_id": "birdquiz-pi-01",
  "nickname": "peter",
  "started_at_utc": "2026-12-01T11:55:00Z",
  "finished_at_utc": "2026-12-01T12:00:00Z",
  "mode": "challenge",
  "total_score": 3475,
  "total_correct": 4,
  "questions_total": 4,
  "per_question": [
    {
      "question_id": "challenge-001",
      "selected_index": 3,
      "correct_index": 3,
      "is_correct": true,
      "elapsed_ms_monotonic": 1800,
      "awarded_score": 920
    }
  ]
}
```

This payload contract will be documented again in the Cloud API specification before the upload phase is implemented.
