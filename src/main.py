import json
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = ROOT / "models" / "intrusion_detection_pipeline.joblib"
FEATURES_PATH = ROOT / "models" / "feature_names.json"

THRESHOLD = 0.5               # attack probability at or above this = "Attack"
MIN_FEATURE_FRACTION = 0.5    # reject requests with fewer than half the features

state = {}


@asynccontextmanager
async def lifespan(app: FastAPI):
    model = joblib.load(MODEL_PATH)
    try:
        model.set_params(model__n_jobs=1)  # faster for one-row requests
    except ValueError:
        pass
    state["model"] = model
    state["features"] = json.loads(FEATURES_PATH.read_text(encoding="utf-8"))
    yield
    state.clear()


app = FastAPI(
    title="AI Threat Detector",
    description="Classifies a network flow as Normal or Attack.",
    version="1.0.0",
    lifespan=lifespan,
)

FiniteNumber = Annotated[float, Field(allow_inf_nan=False)]


class FlowRequest(BaseModel):
    features: dict[str, FiniteNumber | None] = Field(
        ..., description="Network-flow features by name. null = missing."
    )


class PredictionResponse(BaseModel):
    label: str
    is_attack: bool
    attack_probability: float
    threshold: float
    features_received: int
    features_missing: int
    latency_ms: float


@app.get("/health")
def health():
    return {"status": "ok", "n_features": len(state["features"])}


@app.get("/features")
def features():
    return {"features": state["features"]}


@app.post("/predict", response_model=PredictionResponse)
def predict(req: FlowRequest):
    start = time.perf_counter()
    expected = state["features"]

    unknown = sorted(set(req.features) - set(expected))
    if unknown:
        raise HTTPException(status_code=422, detail=f"Unknown features: {unknown[:5]}")

    provided = {k: v for k, v in req.features.items() if v is not None}
    if len(provided) < MIN_FEATURE_FRACTION * len(expected):
        raise HTTPException(
            status_code=422,
            detail=f"Too few features: got {len(provided)}, need at least "
                   f"{int(MIN_FEATURE_FRACTION * len(expected))} of {len(expected)}.",
        )

    # Missing columns become NaN; the pipeline's imputer fills them in.
    row = pd.DataFrame([provided], columns=expected).astype("float32")
    prob = float(state["model"].predict_proba(row)[0, 1])
    is_attack = prob >= THRESHOLD

    return PredictionResponse(
        label="Attack" if is_attack else "Normal",
        is_attack=is_attack,
        attack_probability=round(prob, 4),
        threshold=THRESHOLD,
        features_received=len(provided),
        features_missing=len(expected) - len(provided),
        latency_ms=round((time.perf_counter() - start) * 1000, 2),
    )