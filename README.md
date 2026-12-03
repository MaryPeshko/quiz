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

CSP

Set env value (optional):

BIRDQUIZ_CSP_MODE=strict
BIRDQUIZ_CSP_MODE=relaxed
BIRDQUIZ_CSP_MODE=off

If not set:

APP_ENV=production -> strict
APP_ENV=development -> relaxed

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

### Raspberry Pi / Linux development host

Python 3.14 and the native build toolchain are required before installing `evdev`.

```sh
sudo apt update
sudo apt install build-essential python3.14-dev
```

Confirm that the compiler header exists in the Python 3.14 include directory:

```sh
python3.14 -c "import sysconfig; print(sysconfig.get_paths()['include'])"
ls "$(python3.14 -c "import sysconfig; print(sysconfig.get_paths()['include'])")/Python.h"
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

The exact physical encoder key-report mapping remains the encoder's configured mapping. The `evdev` adapter and laptop keyboard simulator emit the same logical input events. A keyboard or this HID keyboard report is sufficient; no joystick/gamepad API is required.

## pytest

- `test_api.py`: Covers health/config, CSP, nickname validation, unknown fields, challenge lifecycle, and admin login/session/logout.
- `test_domain.py`: Covers question loading, hidden characters, scoring boundaries, nicknames, streaks, timer conversion, and answer lifecycle.
- `test_persistence.py`: Covers SQLite initialization, run/queue persistence, nickname uniqueness, leaderboard retrieval, and CSV creation.

```bash
PYTHONPATH=src .venv/bin/python -m compileall -q src tests && 
PYTHONPATH=src .venv/bin/python -m pytest -q
```

