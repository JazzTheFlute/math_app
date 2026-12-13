# math_app

Personal adaptive math-skill trainer built with a **Python FastAPI + SymPy + NumPy** math engine and a **Flutter** client for Desktop and Android.

## Features
- **Adaptive Placement & Manual Start:** 10-question diagnostic placement ("Gauge My Level" with skip option) or direct selection across 5 custom mastery tiers (`Foundations`, `Intermediate`, `Advanced`, `Undergraduate`, `Olympiad`) with academic standard equivalents.
- **Endless Depth-First Progression:** Parameterized `SymPy`/`NumPy` question generation and symbolic equivalence grading. Harder topics require longer consecutive-correct streaks $K(d) = 3 + \lfloor 0.7(d-1) \rfloor$, with a toggleable **Soft Step-Back (default)** or **Strict Reset** on misses.
- **Question of the Day & Practice Mode:** Deterministic daily quiz tracking your daily streak alongside unlimited adaptive practice.
- **Concept Deep-Dive & Sandbox:** Intuition, LaTeX rules, step-by-step worked examples, common pitfalls, and an interactive `SymPy` expression sandbox.

## Backend Setup & Run

```bash
uv venv .venv
source .venv/bin/activate
uv pip install -e ".[dev]"

# Run tests
pytest -v

# Start FastAPI server (bind 0.0.0.0 so Android on your LAN/Tailscale can connect)
uvicorn math_app.main:app --host 0.0.0.0 --port 8000
```

## Flutter Client (Desktop & Android)

```bash
cd app
flutter pub get
flutter test

# Desktop (Linux)
flutter run -d linux

# Android APK
flutter build apk --debug
```

In the app's **Settings** screen, set **FastAPI Server URL** to `http://127.0.0.1:8000` on desktop, `http://10.0.2.2:8000` on an Android emulator, or your desktop/Tailscale IP (`http://<ip>:8000`) on a physical phone.
