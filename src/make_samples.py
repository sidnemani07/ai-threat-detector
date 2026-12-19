import json
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
features = json.loads((ROOT / "models" / "feature_names.json").read_text())
test = pd.read_parquet(ROOT / "data" / "processed" / "test.parquet")

parts = []
if "Label" in test.columns:
    for label, group in test.groupby("Label"):
        n = 25 if str(label).upper() == "BENIGN" else 5
        parts.append(group.sample(min(n, len(group)), random_state=42))
else:
    for value, group in test.groupby("is_attack"):
        parts.append(group.sample(min(25, len(group)), random_state=42))

samples = pd.concat(parts).sample(frac=1, random_state=42)
keep = features + ["is_attack"] + (["Label"] if "Label" in samples.columns else [])

out = ROOT / "data" / "samples"
out.mkdir(parents=True, exist_ok=True)
samples[keep].to_csv(out / "sample_flows.csv", index=False)
print(f"Saved {len(samples)} sample flows to {out / 'sample_flows.csv'}")