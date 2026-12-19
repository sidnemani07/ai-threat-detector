import json
import statistics
import time

import pandas as pd
import pytest
from fastapi.testclient import TestClient

from src.main import FEATURES_PATH, MODEL_PATH, ROOT, app

SAMPLES_PATH = ROOT / "data" / "samples" / "sample_flows.csv"

pytestmark = pytest.mark.skipif(
    not (MODEL_PATH.exists() and SAMPLES_PATH.exists()),
    reason="Model or sample data not present (run notebooks and make_samples.py).",
)


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:  # "with" runs the startup code that loads the model
        yield c


@pytest.fixture(scope="module")
def feature_names():
    return json.loads(FEATURES_PATH.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def samples():
    return pd.read_csv(SAMPLES_PATH)


def to_payload(row, feature_names):
    feats = {f: (None if pd.isna(row[f]) else float(row[f])) for f in feature_names}
    return {"features": feats}


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_valid_request(client, samples, feature_names):
    r = client.post("/predict", json=to_payload(samples.iloc[0], feature_names))
    assert r.status_code == 200
    body = r.json()
    assert body["label"] in ("Normal", "Attack")
    assert 0.0 <= body["attack_probability"] <= 1.0


def test_some_missing_values_are_tolerated(client, samples, feature_names):
    payload = to_payload(samples.iloc[0], feature_names)
    payload["features"][feature_names[0]] = None
    r = client.post("/predict", json=payload)
    assert r.status_code == 200
    assert r.json()["features_missing"] >= 1


def test_unknown_feature_rejected(client, samples, feature_names):
    payload = to_payload(samples.iloc[0], feature_names)
    payload["features"]["Not A Real Feature"] = 1.0
    assert client.post("/predict", json=payload).status_code == 422


def test_non_numeric_value_rejected(client, samples, feature_names):
    payload = to_payload(samples.iloc[0], feature_names)
    payload["features"][feature_names[0]] = "abc"
    assert client.post("/predict", json=payload).status_code == 422


def test_too_few_features_rejected(client):
    assert client.post("/predict", json={"features": {}}).status_code == 422


def test_wrong_shape_rejected(client):
    assert client.post("/predict", json={"nonsense": 1}).status_code == 422


def test_sample_predictions_roughly_agree_with_truth(client, samples, feature_names):
    correct = 0
    for _, row in samples.iterrows():
        body = client.post("/predict", json=to_payload(row, feature_names)).json()
        correct += int(body["is_attack"]) == int(row["is_attack"])
    assert correct / len(samples) >= 0.8  # a smoke test, not a benchmark


def test_response_time(client, samples, feature_names):
    payload = to_payload(samples.iloc[0], feature_names)
    client.post("/predict", json=payload)  # warm-up
    times = []
    for _ in range(50):
        t0 = time.perf_counter()
        assert client.post("/predict", json=payload).status_code == 200
        times.append((time.perf_counter() - t0) * 1000)
    times.sort()
    median, p95 = statistics.median(times), times[int(0.95 * len(times)) - 1]
    print(f"\nmedian {median:.1f} ms | p95 {p95:.1f} ms")
    assert median < 500