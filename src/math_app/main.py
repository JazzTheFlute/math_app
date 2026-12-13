from contextlib import asynccontextmanager
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
import numpy as np
from sympy import simplify
from sympy.parsing.sympy_parser import parse_expr

from math_app.api import router as api_v1_router
from math_app.db.database import get_session_factory, init_db
from math_app.engine.progression import ensure_profile, ensure_progress_map


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    with get_session_factory()() as db:
        profile = ensure_profile(db)
        ensure_progress_map(db, profile.id)
    yield


app = FastAPI(title="math_app", version="0.3.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_v1_router)


class SimplifyRequest(BaseModel):
    expression: str = Field(..., min_length=1, description="Mathematical expression to simplify")


class SimplifyResponse(BaseModel):
    input: str
    simplified: str


class StatsRequest(BaseModel):
    values: list[float] = Field(..., min_length=1, description="List of numeric values")


class StatsResponse(BaseModel):
    count: int
    mean: float
    std: float
    min: float
    max: float


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/simplify", response_model=SimplifyResponse)
def simplify_expression(payload: SimplifyRequest) -> SimplifyResponse:
    try:
        expr = parse_expr(payload.expression)
        result = simplify(expr)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Invalid expression: {exc}") from exc
    return SimplifyResponse(input=payload.expression, simplified=str(result))


@app.post("/stats", response_model=StatsResponse)
def compute_stats(payload: StatsRequest) -> StatsResponse:
    arr = np.asarray(payload.values, dtype=float)
    return StatsResponse(
        count=int(arr.size),
        mean=float(np.mean(arr)),
        std=float(np.std(arr)),
        min=float(np.min(arr)),
        max=float(np.max(arr)),
    )


def _resolve_web_dir() -> Path:
    override = os.environ.get("MATH_APP_WEB_DIR")
    if override:
        return Path(override)
    flutter_web = Path(__file__).resolve().parents[2] / "app" / "build" / "web"
    if flutter_web.is_dir():
        return flutter_web
    return Path(__file__).resolve().parent / "static"


_WEB_DIR = _resolve_web_dir()
if _WEB_DIR.is_dir():
    app.mount("/", StaticFiles(directory=str(_WEB_DIR), html=True), name="web")
