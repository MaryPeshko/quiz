the stack, security requirements, and working method belong

## Stack

Raspberry Pi local runtime:

- Python 3.12+
- FastAPI + Uvicorn (local API for kiosk UI)
- SQLite (runs, queue, local leaderboard data)
- Pytest
- GPIO/LED layer via adapter pattern (real Pi adapter + simulator adapter)
- Arcade input on the Pi uses a ZERO DELAY ENCODER USB controller presenting as a USB HID keyboard; consume it as keyboard events
- A keyboard simulator emits the same logical input events for laptop development

Kiosk frontend:

- TypeScript + React + Vite
- Chromium kiosk mode on Pi

Cloud side (VPS):

- TypeScript + Fastify ingest API
- SQLite
- Static leaderboard/about site (same domain)
- Nginx reverse proxy + TLS

WORKING METHOD

1. First, output a short plan and list anything ambiguous. Wait for my approval before writing code.
2. Finalize contracts and boundaries. Freeze question schema, run payload schema, HMAC headers, retry queue format. Confirm trust boundary: scoring only in Pi backend.
3. Build in this order
- game logic and scoring. Pure Python domain modules first (timers, scoring, streak, challenge lifecycle).
- simulator - Keyboard simulator adapter matching the logical USB HID events.
- UI - React kiosk flow for Free Play and Challenge.
- LEDs - Add LED state machine/events to hardware abstraction and simulator feedback.
- leaderboard - Persist challenge runs in SQLite, export/update CSV snapshot.
- upload - Durable queue, backoff, idempotency, reboot-safe worker.
- website - Fastify ingest endpoint + static leaderboard/about pages.
4. Write tests for scoring, streak logic, nickname validation, and HMAC verification.
5. Do not add features outside this spec. Ask if something is unclear. Add prerequisits in README.md file.