# AI Threat Detector

A machine-learning intrusion detector trained on the CIC-IDS2017 network-flow dataset.
It labels a network flow as **attack** or **benign**.

- `src/main.py` is a FastAPI service with `/health`, `/features` and `/predict`.
- `dashboard/app.py` is a Streamlit dashboard that sends flows to the API and shows the result.
- `notebooks/` holds data cleaning (01) and model training (02).
- The model is a scikit-learn pipeline in `models/intrusion_detection_pipeline.joblib` that uses 78 flow features.

## Results

On the held-out test set ([full report](reports/model_evaluation.md)):

| model | accuracy | recall | false-positive rate |
| --- | --- | --- | --- |
| Baseline (always benign) | 0.8346 | 0.0 | 0.0 |
| Logistic Regression | 0.958 | 0.8603 | 0.0227 |
| Random Forest (selected) | 0.9987 | 0.9948 | 0.0006 |

These numbers are likely optimistic. The train/test split was random, and 4.23% of test rows
have a near-identical match in training. The report lists the limitations.

## Run it

```bash
pip install -r requirements-deploy.txt
uvicorn src.main:app --port 8000          # terminal 1
streamlit run dashboard/app.py            # terminal 2
python -m pytest                          # tests
```

## Hosted demo

`start.sh` runs both parts in one container for Railway. The API listens only on
127.0.0.1 inside the container, and the dashboard is public on `$PORT`.
GitHub Actions runs the tests on each push, and Railway deploys only commits that pass.
