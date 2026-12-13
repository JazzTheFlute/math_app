from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
import numpy as np
from sympy import simplify
from sympy.parsing.sympy_parser import parse_expr

app = FastAPI(title="math_app", version="0.1.0")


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
