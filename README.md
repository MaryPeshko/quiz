# Bird Quiz

## Run

```bash
source .venv/bin/activate
# Start FastAPI via Python module
# Default mode is development
PYTHONPATH=src python -m uvicorn birdquiz.api.app:app --host 127.0.0.1 --port 8000 --reload
```

Dev mode run:
```bash
APP_ENV=development PYTHONPATH=src python -m uvicorn birdquiz.api.app:app --host 127.0.0.1 --port 8000 --reload
```

Prod mode run:
```bash
APP_ENV=production PYTHONPATH=src python -m uvicorn birdquiz.api.app:app --host 127.0.0.1 --port 8000
```

Quick check after start:

http://127.0.0.1:8000/api/health

## Run FastAPI and React together

FastAPI and the React kiosk are separate development processes. The React dev server proxies `/api/*` requests to FastAPI on port 8000.

From the project root, start FastAPI in the first terminal:

```bash
source .venv/bin/activate
PYTHONPATH=src python -m uvicorn birdquiz.api.app:app --host 127.0.0.1 --port 8000 --reload
```

From a second terminal, install and start the React app:

```bash
cd web
npm install
npm run dev
```

Open the kiosk at `http://127.0.0.1:5173`. FastAPI remains available at `http://127.0.0.1:8000`, and its API documentation is at `http://127.0.0.1:8000/docs`.

For a production-style frontend build:

```bash
cd web
npm run build
npm run preview
```

The preview server normally listens at `http://127.0.0.1:4173`, but it still uses the `/api` proxy only if the Vite preview configuration includes one. For this project, run React through `npm run dev` while developing so `/api/*` reaches FastAPI.

## Prerequisites

### Challenge tournament

- **Set the PIN:** Set `BIRDQUIZ_ADMIN_PIN=1234` in `/etc/birdquiz/env` (production) or `etc/birdquiz/env` (development). Restrict the file with `chmod 600`; restart the API after changing it. Never commit the file.
- **Enable/disable:** On the start screen, hold M for 3 seconds and enter the PIN. Choose Enable or Disable Challenge, then enter the PIN again to confirm.

### Raspberry Pi / Linux development host

Python 3.14 is required.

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

Additional system packages may be required for the selected Pi LED and audio hardware adapters, and will be documented when those adapters are implemented.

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

CSP

Set env value (optional):

BIRDQUIZ_CSP_MODE=strict
BIRDQUIZ_CSP_MODE=relaxed
BIRDQUIZ_CSP_MODE=off

If not set:

APP_ENV=production -> strict
APP_ENV=development -> relaxed

