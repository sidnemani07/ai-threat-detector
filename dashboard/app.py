import os
from pathlib import Path

import pandas as pd
import requests
import streamlit as st

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")
SAMPLES_PATH = Path(__file__).resolve().parents[1] / "data" / "samples" / "sample_flows.csv"
EXTRA_COLS = ["is_attack", "Label"]

st.set_page_config(page_title="AI Threat Detector", page_icon="🛡️", layout="wide")
st.title("AI Threat Detector")
st.caption("Pick a sample network flow, send it to the model API, and see the verdict.")


@st.cache_data
def load_samples():
    return pd.read_csv(SAMPLES_PATH)


def to_payload(row, feature_cols):
    feats = {c: (None if pd.isna(row[c]) else float(row[c])) for c in feature_cols}
    return {"features": feats}


def call_api(payload):
    r = requests.post(f"{API_URL}/predict", json=payload, timeout=10)
    r.raise_for_status()
    return r.json()


samples = load_samples()
feature_cols = [c for c in samples.columns if c not in EXTRA_COLS]

# Is the API reachable?
try:
    requests.get(f"{API_URL}/health", timeout=3).raise_for_status()
    st.sidebar.success(f"API connected: {API_URL}")
except requests.RequestException:
    st.sidebar.error(f"Cannot reach the API at {API_URL}. Start it first.")
    st.stop()

st.sidebar.header("Choose a flow")
idx = st.sidebar.selectbox(
    "Sample flow", range(len(samples)), format_func=lambda i: f"Flow #{i + 1}"
)
row = samples.iloc[idx]

left, right = st.columns([2, 1])

with left:
    st.subheader("Flow features")
    st.dataframe(row[feature_cols].rename("value").to_frame())

with right:
    st.subheader("Verdict")
    if st.button("Analyze this flow", type="primary"):
        try:
            result = call_api(to_payload(row, feature_cols))
        except requests.RequestException as e:
            st.error(f"Request failed: {e}")
        else:
            if result["is_attack"]:
                st.error(f"ATTACK  ({result['attack_probability']:.1%})")
            else:
                st.success(f"NORMAL  ({1 - result['attack_probability']:.1%} confident)")
            st.progress(result["attack_probability"], text="Attack probability")
            st.metric("Response time", f"{result['latency_ms']} ms")

            truth = "Attack" if row["is_attack"] == 1 else "Normal"
            detail = f" ({row['Label']})" if "Label" in row else ""
            if truth == result["label"]:
                st.info(f"Matches the dataset label: {truth}{detail}")
            else:
                st.warning(f"Disagrees with the dataset label: {truth}{detail}")
            st.caption("Model predictions are not proof. A human should verify alerts.")

st.divider()
if st.button("Score all sample flows"):
    rows = []
    for i in range(len(samples)):
        res = call_api(to_payload(samples.iloc[i], feature_cols))
        rows.append({
            "flow": i + 1,
            "true": "Attack" if samples.iloc[i]["is_attack"] == 1 else "Normal",
            "predicted": res["label"],
            "attack_probability": res["attack_probability"],
        })
    out = pd.DataFrame(rows)
    st.metric("Agreement with dataset labels", f"{(out['true'] == out['predicted']).mean():.0%}")
    st.dataframe(out)