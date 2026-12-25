# Bird Quiz

## Run

### Development mode

Development mode uses the simulator LED adapter. Start both the FastAPI backend
and Vite development server with:

```bash
make -j2 dev
```

Open the kiosk at `http://127.0.0.1:5173`. FastAPI is available at
`http://127.0.0.1:8000`, and its API documentation is at
`http://127.0.0.1:8000/docs`.

### Production mode

Production mode selects the Raspberry Pi LED adapter (`pi5neo`). It builds the
frontend and serves the build with Vite's preview server, while starting the API
with `APP_ENV=production`:

```bash
make prod
```

The production-style kiosk is at `http://127.0.0.1:4173`; FastAPI remains at
`http://127.0.0.1:8000`. Vite preview proxies `/api/*` to the local API. The
physical Pi LED adapter is enabled only in production mode; development uses
the simulator adapter.

To check API readiness after either mode starts:

```bash
make health
```

Stop the API with `make stop`; stop the Vite process separately with Ctrl+C.

## Prerequisites

### Production database directory

Production stores its SQLite database in `/var/lib/birdquiz`. Before the first
`make prod`, create this directory and assign it to the account that runs the
API (here, the current user):

```sh
sudo install -d -o "$USER" -g "$(id -gn)" -m 0750 /var/lib/birdquiz
```

### Challenge tournament

- **Startup state:** Challenge is disabled automatically whenever the development or production API starts. It can only be enabled again through the PIN-protected Admin menu.
- **Set the PIN:** Set `BIRDQUIZ_ADMIN_PIN=1234` in `/etc/birdquiz/env` (production) or `etc/birdquiz/env` (development). Restrict the file with `chmod 600`; restart the API after changing it. Never commit the file.
- **Enable/disable:** On the start screen, hold M for 3 seconds and enter the PIN. Choose Enable or Disable Challenge, then enter the PIN again to confirm. Restarting the API automatically disables Challenge again.

### Raspberry Pi / Linux development host

Python 3.14 is required (3.13 for Raspberry Pi OS)

```sh
sudo apt update
sudo apt install python3.14
```

The virtual environment must use Python 3.14:

```sh
/usr/bin/python3.14 -m venv .venv
source .venv/bin/activate
# python inside an activated venv always points to that venv interpreter.
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt
```

The production LED adapter uses `pi5neo` over SPI (`/dev/spidev0.0`) for 50 LEDs. Enable SPI and grant the service account access to the SPI device before running `make prod`. The strip is initialized to steady yellow and cleared during service shutdown. Correct/wrong feedback lasts 4 seconds; rainbow chase lasts 5 seconds and then returns to yellow. Rainbow chase steps every 50 ms.

Current driver color tuples are yellow `(100, 255, 0)`, red `(0, 255, 0)`, and green `(255, 0, 0)`, with GRB channel order. Verify the physical colors on the actual strip before production use; the tuples follow the tested setup as specified and may not correspond to their labels on every strip.

Development uses the simulator LED adapter, which tracks LED state in memory and
does not control physical LEDs. The Pi adapter is selected when `APP_ENV=production`;
it uses `pi5neo` to drive the physical strip over SPI in the backend process.

### Arcade input

The Raspberry Pi arcade controls use a ZERO DELAY ENCODER USB controller. It presents to Linux as a USB HID keyboard, not a GPIO input or direct joystick implementation. Configure the encoder to emit the logical key mapping below; each physical arcade control maps to exactly one key:

- `M`: menu/admin entry
- `1`: B1 / answer 1
- `2`: B2 / answer 2
- `3`: B3 / answer 3
- `4`: B4 / answer 4
- Arrow keys: nickname and PIN selection

The exact physical encoder key-report mapping remains the encoder's configured mapping. The program listens for keyboard events and maps them to logical input events; laptop keyboard simulation must emit the same logical events. No joystick/gamepad API is required.

## pytest

- `test_api.py`: Covers health/config, CSP, nickname validation, unknown fields, challenge lifecycle, and admin login/session/logout.
- `test_domain.py`: Covers question loading, hidden characters, scoring boundaries, nicknames, streaks, timer conversion, and answer lifecycle.
- `test_persistence.py`: Covers SQLite initialization, run/queue persistence, nickname uniqueness, leaderboard retrieval, and CSV creation.

```bash
PYTHONPATH=src .venv/bin/python -m compileall -q src tests && 
PYTHONPATH=src .venv/bin/python -m pytest -q
```

## Free Play event log

The backend appends one JSON object per line to `data/freeplay_events.jsonl`
after each accepted answer or accepted timeout. Each event includes a UTC
timestamp, session and question IDs, language, the selected answer's zero-based
choice position and text, and its correctness. For timeouts, `answer_id`,
`answer_text`, and `correct` are `null`. Rejected submissions are not recorded.
The file is created automatically when the first event is recorded and can be read line-by-line by external analysis tools.

## Challenge event log

Challenge activity is appended to `data/challenge_events.jsonl`. The log
contains one answer event and a cumulative session snapshot after each accepted
answer or timeout. Records include the nickname, challenge/question IDs,
selected and correct answer IDs/text, correctness, and answered question count.
A final snapshot marks a session `completed` or `interrupted` (for example,
`admin_stop`, `audio_unavailable`, or `server_shutdown`). Rejected answers are
not recorded. The output path can be changed with `BIRDQUIZ_CHALLENGE_EVENTS_PATH`.

CSP

Set env value (optional):

BIRDQUIZ_CSP_MODE=strict
BIRDQUIZ_CSP_MODE=relaxed
BIRDQUIZ_CSP_MODE=off

If not set:

APP_ENV=production -> strict
APP_ENV=development -> relaxed

Dev mode run:
```bash
APP_ENV=development PYTHONPATH=src python -m uvicorn birdquiz.api.app:app --host 127.0.0.1 --port 8000 --reload
```

Prod mode run:
```bash
APP_ENV=production PYTHONPATH=src python -m uvicorn birdquiz.api.app:app --host 127.0.0.1 --port 8000
```

