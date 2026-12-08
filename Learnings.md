- Manifest

A manifest is a small metadata file that describes a set of files: what they are, how they belong together, and how to use them. The word comes from the old sense of "making something clear or visible." In web and software work, it is usually a JSON or YAML file that sits next to the assets and tells the program how to handle them.

You already see manifests in everyday web use. A Docker manifest describes what to run.

For your animation, the manifest is a file next to the frames that says what the set of images is:

```json
{
  "frames": 3,
  "fps": 2,
  "width": 64,
  "height": 64,
  "loop": true
}
```



----

Plan work with agents in VS Code

https://code.visualstudio.com/docs/agents/run/planning

Read the full plan

Run `Chat: Show Memory Files` from the Command Palette (`Ctrl+Shift+P`) and select the session's `plan.md`. The plan is stored in session memory at `/memories/session/plan.md`, not as a project file.

---

## HMAC header schema & CSP header

They protect two different trust boundaries in your architecture

### HMAC header schema

Sign an HTTP request using hash-based message authentication code (HMAC)

https://learn.microsoft.com/en-us/azure/communication-services/tutorials/hmac-header-tutorial?pivots=programming-language-python


HMAC header schema protects server-to-server authenticity (between Pi and cloud).

- Problem it solves: someone can fake score uploads to your VPS endpoint if requests are not cryptographically signed.
- Why it matters here: your rule is “score is trusted only if computed on Pi backend.” HMAC lets cloud verify the payload came from a trusted Pi instance and was not modified in transit.
- Why schema matters: both sides must agree exactly on header names, timestamp format, signature algorithm, and canonical string. If this is not frozen early, valid requests fail or weak checks slip in.
- Threats reduced: forged leaderboard submissions, payload tampering, replay attacks (with timestamp freshness).

### CSP header

Content-Security-Policy (CSP) header

The HTTP Content-Security-Policy response header allows website administrators to control resources the user agent is allowed to load for a given page.

https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy

CSP secures what the browser is allowed to run.

- Problem it solves: malicious script execution in kiosk UI or website pages.
- Why it matters here: even if your frontend is mostly local/static, user-controlled fields (nickname, question text, metadata) can become injection vectors if any rendering mistake happens.
- CSP is a second safety layer: if unsafe HTML/script sneaks in, the browser policy blocks execution.
- Threats reduced: XSS, third-party script injection, data exfiltration from browser context.

XSS - Cross-site scripting. XSS risk happens when a web application lets attackers inject malicious scripts (usually JavaScript) into pages viewed by other users.


----

How to hide a file from agent in VS Code?

`search.exclude`. It keeps Learnings.md visible in VS Code and committed to GitHub, but excludes it from agent text searches.

Add this to `.vscode/settings.json`:
```json
{
  "search.exclude": {
    "**/Learnings.md": true
  }
}
```


----

Admin PIN

```bash
sudo install -d -m 700 /etc/birdquiz
sudo sh -c 'printf "%s\n" "BIRDQUIZ_ADMIN_PIN=\"0801\"" > /etc/birdquiz/env'
sudo chown root:birdquiz /etc/birdquiz/env
sudo chmod 600 /etc/birdquiz/env
```

Permissions locked down so only root and the birdquiz group can read it.

Mode 700, so only root can enter or list it.

`sudo chown root:birdquiz /etc/birdquiz/env` sets the file's owner to root and its group to `birdquiz`.

`sudo chmod 600 /etc/birdquiz/env` makes the file readable and writable only by its owner (root), so the group and everyone else get no access.

FastAPI will load this value only through systemd:

`EnvironmentFile=/etc/birdquiz/env`

-----

Raspberry Pi USB-HID library: Python `evdev` or the operating-system keyboard event interface?

I chose `evdev`. `evdev` is a Python wrapper around that same interface, so the real choice is between reading raw device events and going through a higher-level layer such as X11/Wayland events, `pynput`, or the terminal's stdin.


----


for `evdev` - prerequisites `build-essential` package.

`evdev` includes a C extension.
When pip can't find a prebuilt wheel, `pip` needs:
- a C compiler and build tools (`gcc`, `make`), which the `build-essential` package provides.
- Python's C header files (`Python.h`), which are in the `python3.14-dev package`. Python's runtime doesn't include them, so the compiler can't build code that uses Python's C API without them.

----


### Coding plan for Phase 2

1. Add a Python package structure using a virtual environment with Python 3.14.
2. Implement and test question loading and strict validation for `challenge_questions.json`.
3. Implement pure domain modules for:
- Monotonic timers
- Scoring and streaks
- Nickname validation
- Challenge lifecycle
- UUID run IDs and backend-owned run payloads
4. Define hardware interfaces for keyboard input, LEDs, and audio.
5. Implement a keyboard/simulator adapter using:
- M
- 1–4
- Arrow keys
6. Implement a Raspberry Pi USB-HID adapter for the ZERO DELAY ENCODER.
7. Add SQLite repositories and tables for:
- Challenge runs
- Upload queue entries
- Admin actions
- Local leaderboard records
8. Add CSV leaderboard snapshot generation.
9. Implement FastAPI /api/* endpoints according to api.md.
10. Add loopback-only binding, CSP headers, size/rate limits, and unknown-field rejection.
11. Implement server-side admin PIN authentication using BIRDQUIZ_ADMIN_PIN="0801" from env.
12. Add Pytest coverage for questions, timers, scoring, streaks, nicknames, persistence, APIs, and PIN authentication.
13. Update README.md with setup and local runtime instructions.


Generated files summary:

- `api/app.py`: Implements health/config/question, nickname, challenge, leaderboard, admin, loopback, CSP, 64 KiB limits, and rate limiting endpoints.
- `api/models.py`: Defines strict Pydantic request models; rejects unknown fields and validates answer indexes/language/PIN length.
- `domain/questions.py`: strict JSON and translation validation.
- `domain/scoring.py`: scoring formula and nickname syntax.
- `domain/streak.py`: rainbow-trigger helper.
- `domain/challenge.py`: challenge lifecycle, timer, scoring, and run payload.
- `hardware/ports.py`: input, LED, and audio protocols.
- `hardware/simulator.py`: keyboard and simulated hardware adapters.
- `persistence/database.py`: SQLite schema.
- `persistence/repository.py`: leaderboard, CSV, queue, nickname, and admin-log operations.
- `config.py`: environment and database-path configuration.
- `domain/__init__.py`, `hardware/__init__.py`, `persistence/__init__.py`, `__init__.py` etc.: package exports.


---

Short conspect for `src/birdquiz/config.py`:

1. Purpose of this file

  This is the central configuration layer for the app. It defines what settings exist, where values come from (defaults vs env files), and computes mode-dependent values like database path.

2. `BaseSettings` (from `pydantic-settings`)

  `Settings` inherits from `BaseSettings` so fields are automatically populated from:

  - Default values in the class
  - Environment variables
  - Env files configured in model_config

This gives you typed, validated config instead of manually reading os.environ everywhere.

3. `SettingsConfigDict`

`SettingsConfigDict` is used to configure loading behavior:

- `env_file=(".env", "etc/birdquiz/env")`: read config from both files

4. What settings are defined

  The class declares core runtime values:

  - app_env: mode selector (default development)
  - birdquiz_device_id
  - birdquiz_admin_pin
  - birdquiz_database_path
  - birdquiz_csv_path

5. Two-mode logic (development vs production)

The mode behavior is implemented in `database_path` property:

- If `app_env == production`, DB path is fixed to `/var/lib/birdquiz/birdquiz.sqlite3`
- Otherwise (development), DB path uses birdquiz_database_path (default `birdquiz.sqlite3`)


----

React audio

new Audio(...) creates a browser audio request.

```typescript
const audio = new Audio(ASSETS.audio.attract)
```

Vite serves files in `public/` directory. The root `assets/audio/...` copy is the source asset, but React only uses it because it is published under `web/public/assets/audio/...`.

<audio autoPlay> requests and plays the audio URL.

`onPlaying`: React Event Handler

A handler is a function passed to React as an event response. Handlers commonly use on names: `onClick`.

it triggers `handleAudioPlaying()`. It listens for the browser’s playing event.

```typescript
{question.media && <audio
        autoPlay
        controls
        src={question.media.src ? `/${question.media.src}` : ASSETS.audio.attract}
        onPlaying={handleAudioPlaying}
      />}
```

When playback confirms that audio is actually playing, React calls `handleAudioPlaying`.
`handleAudioPlaying()` calls `onStartAudioTimer(...)`.

`onStartAudioTimer` is a **callback prop**, not a handler imported from App.
A callback prop is a function passed from a parent component to a child, allowing the child to notify or request work from the parent.

Parent and child describe component relationships in the same JavaScript execution context:

- `App` renders `ChallengeScreen`; therefore `App` is the parent.
- `ChallengeScreen` is the child.

```typescript
const handleAudioPlaying = () => {
    if (!isAudio || !challengeId || timerStartRequested.current) return
    timerStartRequested.current = true

    void onStartAudioTimer(challengeId, question.id)
      .then(() => {
        setRemainingSeconds(12)
        setTimerActive(true)
      })
      .catch(() => {
        timerStartRequested.current = false
      })
  }
```

It appears in `App.tsx` too. It provides the async callback implementation.

`ChallengeScreen`: invokes the callback and handles success/failure.
`App`: performs the HTTP request.


In App.tsx, that callback performs a request to api:

```typescript
await apiPost('/challenges/timer/start', {
  challenge_id: challengeId,
  question_id: questionId,
})
```

--- 

React State
`useState` is a **React Hook** that adds state to a function component. State is data React stores and re-renders the component when changed.

```javascript
const [screen, setScreen] = useState<Screen>('start')
```

It returns an array with two items:

- screen: the current value, initially "start".
- setScreen: the function that updates it.

TypeScript’s <Screen> specifies that screen can only be one of the values defined in Screen (file `web/src/screens/types.ts`).

For example:

```javascript
setScreen('challenge')
```

React updates screen and re-renders App:

```javascript
 {screen === 'challenge' && question &&
        <ChallengeScreen />}
```


----

useRef

useRef stores a mutable value that:

- Persists across React re-renders.
- Does not trigger a re-render when changed.
- Should be used for internal guards or references, not rendered UI state.

```javascript
const timerStartRequested = useRef(false)
```

It's used in `handleAudioPlaying()`"

```javascript
timerStartRequested.current = true
```

A useful distinction:

`useState`: UI state that should cause rendering.
`useRef`: hidden mutable bookkeeping that should not cause rendering.

---

This declares a callback prop, and it is a function.

```javascript
onStartAudioTimer: (
    challengeId: string, questionId: string
  ) => Promise<void>
```

`onStartAudioTimer` must be a function.
It returns a `Promise<void>`.

A `Promise` represents the eventual result of asynchronous work — success or failure.
It means onStartAudioTimer starts work now and later returns:

Success: void means no result value.
Failure: an error.

`.then()` runs after success.
`.catch()` runs after failure.

```typescript
void onStartAudioTimer(challengeId, question.id)
      .then(() => {
        setRemainingSeconds(limitSeconds)
        setTimerActive(true)
      })
      .catch(() => {
        timerStartRequested.current = false
      })
```


