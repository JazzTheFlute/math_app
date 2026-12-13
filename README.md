# math_app

Python math application built with FastAPI, NumPy, and SymPy.

## Setup

```bash
uv venv .venv
source .venv/bin/activate
uv pip install -e ".[dev]"
```

## Run Tests

```bash
pytest
```

## Run Development Server

```bash
uvicorn math_app.main:app --reload --host 0.0.0.0 --port 8000
```
