# PROJECT: Bird quiz arcade game for Raspberry Pi 5

I need to build a web application that I'm going to run on a Raspberry Pi 5 in the Chromium browser in kiosk mode. Players recognize birds by their pixelated appearances or sounds. There are four answer options for each question.

## HARDWARE (with a keyboard simulator for laptop development)

- Arcade input on the Raspberry Pi uses a ZERO DELAY ENCODER USB controller. The device presents itself to Linux as a USB HID keyboard, not as a GPIO-connected input device.
- Raspberry Pi input is consumed by this program as standard keyboard events produced by the configured USB HID mapping.
- Laptop development uses the same logical input contract through a keyboard simulator adapter.
- Confirmed laptop keyboard mapping:
  - `M`: menu/action hold entry point.
  - `1`: B1 / answer option 1 / confirm selected nickname letter.
  - `2`: B2 / answer option 2 / confirm the complete nickname.
  - `3`: B3 / answer option 3 / shift to the left nickname letter.
  - `4`: B4 / answer option 4 / shift to the right nickname letter.
  - Arrow Up: move the nickname selection up.
  - Arrow Down: move the nickname selection down.
  - Arrow Left: move the nickname selection left.
  - Arrow Right: move the nickname selection right.
- The USB encoder must be configured to emit exactly the logical keys above. One physical arcade button or joystick direction maps to one key.
- The application must use an adapter-based hardware abstraction: an input port, an LED port, and an audio port.
- The production input adapter and the keyboard simulator adapter must emit the same logical input events derived from keyboard keys.
- No direct GPIO implementation is required for the arcade encoder buttons because they use USB HID. GPIO may still be used by a separate future LED or hardware implementation; it is not used for encoder button input.
- LEDs and audio use hardware abstractions with Raspberry Pi and simulator implementations. The domain and FastAPI code must not depend directly on GPIO, audio drivers, or hardware libraries.
- LED behavior remains: steady = yellow collor (`100, 255, 0`), green = correct answer, red = wrong answer, rainbow chase (R, G, B in sequence) in the end of the quiz if a player is in a TOP-10 entry AND in case of a streak - 3 correct answer in a row.

## PHASE 2 LOCAL RUNTIME

- Python 3.12 or newer is the supported runtime. Python 3.14 may be used for the current development environment.
- The Python development virtual environment is `.venv` in the project root.
- The local runtime uses FastAPI and Uvicorn.
- Core game logic, timers, scoring, streak state, question selection, and challenge lifecycle must remain pure Python modules with no GPIO, LED, audio, or FastAPI dependencies.
- SQLite storage is `data/birdquiz.sqlite3` in development and `/var/lib/birdquiz/birdquiz.sqlite3` in production.
- The leaderboard CSV snapshot is `data/leaderboard.csv`.
- The SQLite database stores challenge runs, upload queue entries, and admin logs.
- The CSV writer updates the local leaderboard snapshot after a challenge is persisted.
- The local service binds to `127.0.0.1` only. `/api/admin/*` is inaccessible from remote network hosts.
- The local API is documented in `docs/api.md` and exposed through FastAPI OpenAPI `/api/openapi.json` and interactive documentation `/docs`.

## Start Screen UX spec

Main actions on the start screen.

Free Play + Challenge + DE / ENG (change the language)

When idle on start screen, what should happen?
Loop bird anumation + 4 actions + soft audio attract mode (auto-play with fixed low volume, no toggle)

Start screen text:

Title: WHAT BIRD IS IT?

actions:

First row 
B1 Free play & B2 Challenge
Second row
B3 DE / ENG (change language) & B4 Leaderboard

Default language: ENG, persist selection.

Leaderboard shows only local results.

## MODES

### Free Play

Freeplay is a question-at-a-time quiz using `data/freeplay_questions.json`.

- Questions use the same schema as Challenge questions: stable question metadata, bilingual `en`/`de` translations, four answers, and an exact `correct_answer` match. Image questions use `media: null`; audio questions use the existing MP3 metadata format.
- Freeplay question IDs use the separate `freeplay-NNN` form, starting with `freeplay-001`.
- All Freeplay question images and audio files are stored under `assets/freeplay/`; mirror those files under `web/public/assets/freeplay/` so the kiosk can load them locally. Freeplay question paths must not reference `assets/challenge/` or `assets/audio/`.
- Python selects questions randomly from the Freeplay pool without repeats until the pool is exhausted, then shuffles a new cycle. The backend owns question selection, correctness, and authoritative elapsed-time checks.
- The Freeplay session is transient and held in memory only. If the player returns to the start screen and re-enters Freeplay during the same runtime, resume the existing shuffled deck. Any answered or timed-out question counts as passed even if the player leaves before choosing `New question`; re-entry advances to the next question. After a process restart, the session may be discarded and a new one created.
- Image and audio questions use the same 10,000 ms and 12,000 ms limits as Challenge. The backend starts image timing when the question is shown. For audio, React starts playback and calls the Freeplay timer-start endpoint after successful playback; replay does not restart the timer.
- React displays the countdown and submits the selected answer or no-answer event. Freeplay does not award or display points. After an answer or timeout, show whether the answer was correct and show the correct answer.
- After that feedback, offer `New question` on B1 and `Back to startscreen` on B2. If neither is chosen within 15 seconds, return to the start screen. The inactivity countdown starts after answer/timeout; choosing `New question` clears it, and a new inactivity countdown starts only after the next question ends.
- If the player leaves during post-question feedback or the 15-second inactivity countdown expires, return to the start screen. On re-entry, do not restore the old result screen; advance to the next question in the shuffled deck.
- Freeplay has no nickname, scoring, leaderboard, run record, upload, or SQLite persistence. Timing/session state is not written to the database.

What info must be visible before game starts?

For the prototype - only `Start` button.

### Challenge

What info must be visible before game starts?

When enabled, the start-screen `Challenge` button opens the nickname flow. When disabled, it opens an About Challenge screen with a way back to the start screen. The backend must reject Challenge starts while disabled; Free Play remains available.

- Challenge: the player enters a unique lowercase nickname of 3-6 characters. Everyone gets the same questions from `challenge_questions.json`, in fixed JSON order.
- The challenge loads `questions_total` dynamically from the number of entries in `challenge_questions.json`; the prototype currently uses 4 questions.
- The maximum total score is dynamically calculated as `questions_total * 1000`; the prototype maximum is 4000.
- `challenge_questions.json` is the authoritative Challenge question source. It uses bilingual `translations` for `en` and `de`, exactly 4 answers per locale, and an exact `correct_answer` match.

- Timer: For image questions, start the timer when the image is shown. For audio questions, start the timer when React confirms successful playback by calling `POST /api/challenges/timer/start`.
- React starts a 12-second visual countdown after successful audio playback and timer-start confirmation. Replay does not restart the timer.
- Time limit: 10000 ms for image questions, 12000 ms for audio questions.
- Valid answer: t <= limit, where t is the answer time in integer milliseconds, measured by the backend with a monotonic clock.
- Score per question:
    wrong answer, no answer, or t > limit: 0
    correct and valid: max(50, 1000 - floor(1000 * max(0, t - 1500) / (limit - 1500)))
- Total = sum of the question scores, where the range is 0 to `questions_total * 1000`.

Design choice. A floor of 50 points means a correct answer is always worth more than a wrong one (0), even at the limit.

### Challenge prototype

- The first application prototype uses the questions present in `challenge_questions.json`.
- Challenge question count is dynamic: load `questions_total` from the JSON question array and derive the maximum total score as `questions_total * 1000`.
- The first prototype currently contains 4 questions and therefore has a maximum score of 4000.
- `challenge_questions.json` is authoritative for Challenge mode and is bilingual in a `translations` structure for `en` and `de`.
- Each locale provides a `prompt`, exactly 4 answer strings, and a `correct_answer` that exactly matches one answer.

### Nickname

- Nickname length is 3–6 characters.
- Nickname validation uses `^[a-z]{3,6}$` and is lowercase-only.
- A nickname that already exists in local leaderboard records must be rejected.

### Challenge results

- Immediately after a challenge finishes, show the final score and a podium-style local leaderboard.
- The podium shows exactly the top 10 local scores.
- Above the leaderboard, show the player's placement as `You're on X place`.
- The result screen offers a `Back to start` button below the leaderboard.
- If `Back to start` is not pressed, automatically return to the start screen after 10 seconds.
- The player's nickname and result are saved locally before upload is attempted.

### Admin menu

(reachable only through the kiosk controls): enable/disable the Challenge tournament, stop an active Challenge session, and log out. Admin controls are not exposed over the network.

Hold M for 3 seconds on the start screen, then enter the PIN using the four answer buttons. During an active Challenge, the same hold-and-PIN flow allows the admin to stop that session.

- Production secrets are loaded from `/etc/birdquiz/env`.
- The production environment file must have owner access restricted to the service account/root and mode `0600`.
- The environment variable name is `BIRDQUIZ_ADMIN_PIN`.
- Project development and deployment examples use `etc/birdquiz/env.example`; they must never contain the real production PIN or cloud secrets.
- The local copy of the environment file for the project may be stored at `etc/birdquiz/env`, but it must be excluded by `.gitignore` and never committed.
- `/api/admin/*` is served only on loopback and requires successful server-side PIN verification. A browser-only PIN check is not sufficient.
- Challenge availability is manually enabled/disabled only through the PIN-protected start-screen Admin panel. It is disabled automatically on every development or production server startup, even if it was enabled during a previous session. It remains enabled only until that server restarts or an admin disables it. The availability state is stored in SQLite for the current server session. The kiosk reads it from `GET /api/config`; the backend enforces it on every Challenge start. Free Play is unaffected.
- Each availability change requires an active admin session and fresh PIN verification. Rate-limit failed attempts; never store or log PINs.
- Stopping an active Challenge is a separate, PIN-protected action: it terminates that session without saving a result and does not change tournament availability.

Stopping Free Play remains an in-game action and does not require the admin PIN. Stopping a Challenge session requires the admin PIN as described above.

## QUESTIONS

- `challenge_questions.json` is authoritative for Challenge mode.
- Challenge questions contain stable `id`, fixed `position`, `difficulty`, `media`, `image`, and bilingual `translations` for `en` and `de`.
- Every locale contains `prompt`, exactly 4 text answers, and `correct_answer`, which must exactly match one answer.
- Image questions use a media value of `null`. Audio questions use MP3 metadata and remain replayable until the answer timer expires.
- Image questions show a pixelated image. Audio questions play a pre-recorded bird call.

## LEADERBOARD

- After each challenge, append nickname, score, timestamp to SQLite and leaderboard.csv.
- Show the top scores on the Pi screen.
- This sheet should be available on the Raspberry Pi, so players can check where their position is. 
- Upload the result to [WEBSITE_URL] over HTTPS. Use a retry queue. 

## WEBSITE (folder web/)

- Static pages: leaderboard, about the game.
- One ingest endpoint: validates every field, rejects unknown fields, limits body size. Reject requests older than 5 minutes.
- rate limiting with `limit_req`

## UPLOAD QUEUE

- Every finished challenge is saved locally first, with a UUID v4 id generated on the Pi.
- Pending uploads are stored in SQLite with status: pending | sent, and attempt count.
- A background worker retries pending uploads with exponential backoff: 5 s, 10 s, 20 s, ... capped at 10 min.
- Gameplay never waits for the network.
- The server treats a repeated id as success, not as an error.



## SECURITY (mandatory)

- website: HMAC + timestamp verification on ingest
- No open ports on the Pi other than what the kiosk needs. Enable a firewall that allows only SSH from the local network, and disable password SSH.
- Validate all input server-side: nickname ^[a-z]{3,6}$, integer score bounds derived from `questions_total * 1000`, request size limit.
- Compute scores only in the backend.
- Use parameterized SQL. Never pass user data to a shell or eval.
- Device secrets live in `/etc/birdquiz/env` (mode 600), never in the repo or logs.
- Frontend: render text with textContent, never innerHTML. Send a Content-Security-Policy header.
- Log every upload and admin action. Never log secrets.

## ANIMATIONS

- Animated elements are hand-drawn frame sequences by the artist. Source files: `assets/animations/<name>/frame_00.png, frame_01.png, ...`. Each frame has the same canvas size, set in the manifest.
- Each animation has `assets/animations/<name>/manifest.json`: `{"frames": N, "fps": F, "width": W, "height": H, "loop": true|false}`. Validate the manifest on startup and fail with a clear error if a file is missing or the sizes differ.
- Animation files are loaded only from the local `assets/` folder, with fixed names. Never build a file path from user input or from a server response.
- Pixel art details. Set `ctx.imageSmoothingEnabled = false` or the CSS `image-rendering: pixelated` so scaled pixel art stays sharp instead of blurry.

## DONE WHEN

- pytest passes.
- A complete challenge using all questions in `challenge_questions.json` can be played in the simulator.
- An upload to a local mock endpoint succeeds, and a tampered signature is rejected.