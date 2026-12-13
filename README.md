# math_app

Personal adaptive math-skill trainer built with a **Python FastAPI + SymPy + NumPy** math engine, a built-in web frontend, and a **Flutter** client for Desktop and Android.

## Features
- **Adaptive Placement & Manual Start:** 10-question diagnostic placement ("Gauge My Level" with skip option) or direct selection across 5 custom mastery tiers (`Foundations`, `Intermediate`, `Advanced`, `Undergraduate`, `Olympiad`) with academic standard equivalents.
- **20-Topic 5-Tier Curriculum & Endless Progression:** Parameterized `SymPy`/`NumPy` question generation and symbolic equivalence grading across arithmetic, algebra, geometry, probability, trigonometry, logarithms, combinatorics, calculus, linear algebra, and Olympiad number theory/inequalities. Harder topics require longer consecutive-correct streaks $K(d) = 3 + \lfloor 0.7(d-1) \rfloor$, with a toggleable **Soft Step-Back (default)** or **Strict Reset** on misses.
- **Question of the Day & Spaced Repetition:** Deterministic daily quiz tracking your daily streak, unlimited Practice Mode, and spaced-repetition review (`1 -> 3 -> 7 -> 21 -> 60` days).
- **Concept Deep-Dive & Sandbox:** Intuition, LaTeX rules, inline SVG diagrams, step-by-step worked examples, common pitfalls, and an interactive `SymPy` expression sandbox.
- **Analytics & Mistake Log:** Rating history chart, branch accuracy bars, and a recent mistakes review log.

## Quick Start on Windows

1. Double-click `scripts\start_math_app.bat` (or run `python -m uvicorn math_app.main:app --host 0.0.0.0 --port 8000` from the repo root).
2. Your browser opens **`http://127.0.0.1:8000`** automatically, and the terminal prints your **Wi-Fi LAN** and **Tailscale** URLs for connecting from your Android phone.

## Android Access (Native App or Mobile Browser)

- **Fastest (Zero install):** Open the printed `http://<LAN-or-Tailscale-IP>:8000` URL in Chrome on your Android phone (make sure Windows Firewall allows Python on Private networks, or use Tailscale for anywhere access).
- **Native Android App (Flutter APK):** Install the compiled release APK (`math_app-release.apk`) on your phone, tap **Settings**, and set **FastAPI Server URL** to `http://<LAN-or-Tailscale-IP>:8000`.

## Development & Tests

```bash
# Backend tests
pytest -v

# Flutter client tests & builds
cd app
flutter pub get
flutter test
flutter build apk --release
```
