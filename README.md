# AI-Powered Cybersecurity Threat Detector

A machine learning application that classifies network flows as **Normal** or **Attack**. It is trained on the CIC-IDS2017 intrusion detection dataset and served through a FastAPI backend, a Streamlit dashboard and a Docker container, with automated tests and a written analysis of its limitations.

![Dashboard flagging an attack flow](docs/images/dashboard_attack.png)

**Demo video:** [TODO: paste your unlisted YouTube or Drive link]

## What it does

- Takes a network flow (summary statistics such as packet sizes, durations and counts) and returns a verdict, an attack probability and the response time.
- Validates every request, rejecting unknown features, non-numeric values and requests with too many missing features.
- Provides a dashboard where you can pick a sample flow, send it to the API and compare the verdict with the dataset's label.

This is a learning and portfolio project. It is not a production security tool.

## How it works

```mermaid
flowchart LR
    A[Streamlit dashboard] -->|POST /predict| B[FastAPI service]
    B --> C[Pydantic validation]
    C --> D[scikit-learn pipeline: imputer + Random Forest]
    D --> B
    B --> A
```

1. **Data preparation** (`notebooks/01_data_cleaning.ipynb`): combines the eight daily CSV files, removes duplicates, handles infinite and missing values, creates a binary `is_attack` label and saves a stratified 80/20 train/test split.
2. **Model training and evaluation** (`notebooks/02_model_training.ipynb`): compares a baseline, Logistic Regression and Random Forest, then runs three data-leakage checks and selects a model using a security-relevant rule.
3. **Application** (`src/`, `dashboard/`): the saved scikit-learn pipeline is loaded by a FastAPI service, and the Streamlit dashboard talks to it over HTTP.

## Results

| Model | Accuracy | Recall | Precision | F1 | False-positive rate |
| --- | --- | --- | --- | --- | --- |
| Baseline (always "benign") | 0.8346 | 0.0000 | n/a | 0.0000 | 0.0000 |
| Logistic Regression | 0.9580 | 0.8603 | 0.8826 | 0.8713 | 0.0227 |
| **Random Forest (selected)** | **0.9987** | **0.9948** | **0.9971** | **0.9960** | **0.0006** |

The baseline scores 83% accuracy while catching no attacks, which is why accuracy alone was not used. The Random Forest was selected by a rule set in advance: highest recall among models with a false-positive rate of at most 1%. At 0.06%, the Random Forest produces about 600 false alerts per million normal flows.

**These numbers need careful reading.** They come from a random split, so the test set contains the same kinds of attack as the training set, and 4.23% of test rows have a feature-identical match in the training data. In a harder test, a forest was trained on all capture files except one and tested on the file it had not seen. In this dataset the attack types are concentrated in particular capture files, so holding a file out removes whole attack types from training. Recall on the held-out file was below 1% for six of the seven files containing attacks (the exception was DDoS, at 63.5%), while the false-positive rate stayed below 0.5%. The model recognises the attack types it was trained on but largely fails to detect attack types it has not seen. See [docs/responsible_ai.md](docs/responsible_ai.md) for the full analysis.

## Screenshots

### Dashboard

| Normal flow | Attack flow |
| --- | --- |
| ![Dashboard showing a normal verdict](docs/images/dashboard_normal.png) | ![Dashboard showing an attack verdict](docs/images/dashboard_attack.png) |

<!-- Optional: uncomment if you took this screenshot.
![Scoring all sample flows](docs/images/batch_scoring.png)
-->

### API

FastAPI generates interactive documentation at `/docs`.

![API documentation page](docs/images/api_docs.png)

A valid request returns a label, probability and latency:

![Successful prediction response](docs/images/predict_ok.png)

Invalid input is rejected with a `422` error:

![Validation error response](docs/images/predict_422.png)

### Tests

![Passing pytest run](docs/images/tests.png)

The suite has 9 tests covering a valid request, tolerated missing values, unknown features, non-numeric values, too few features, a malformed body, agreement with dataset labels on the sample flows, and response time. In-process latency measured with FastAPI's test client was a median of 9.2 ms and a 95th percentile of 10.0 ms. This excludes network overhead.

<!-- Optional: uncomment if you took this screenshot.
### Docker

![Container running](docs/images/docker_running.png)
-->

## API

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/health` | Confirms the service is up and reports the feature count |
| GET | `/features` | Lists the feature names the model expects |
| POST | `/predict` | Classifies one flow |

Example, using a row from the included sample file:

```python
import pandas as pd
import requests

row = pd.read_csv("data/samples/sample_flows.csv").iloc[0]
features = {k: (None if pd.isna(v) else float(v))
            for k, v in row.items() if k not in ("is_attack", "Label")}

print(requests.post("http://127.0.0.1:8000/predict", json={"features": features}).json())
```

Missing values can be sent as `null`, but at least half of the features must be present.

## Setup (Windows 11, PowerShell, Python 3.12)

```powershell
git clone https://github.com/sidnemani07/ai-threat-detector.git
cd ai-threat-detector

py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

The saved model was trained with scikit-learn **[TODO: version, from `python -c "import sklearn; print(sklearn.__version__)"`]**. Use the same version to load it reliably.

### Run the application

The trained model (`models/`) and sample flows (`data/samples/`) are included, so you can run the app straight away.

```powershell
# Terminal 1: the API
uvicorn src.main:app --reload

# Terminal 2: the dashboard (activate the venv first)
streamlit run dashboard\app.py
```

The API is at http://127.0.0.1:8000/docs and the dashboard at http://localhost:8501.

### Run the tests

```powershell
python -m pytest -s
```

### Reproduce the model from scratch

1. Download `MachineLearningCSV.zip` from the [University of New Brunswick CIC-IDS2017 page](https://www.unb.ca/cic/datasets/ids-2017.html) and extract the CSV files into `data/raw/`.
2. Run `notebooks/01_data_cleaning.ipynb`, then `notebooks/02_model_training.ipynb`.
3. Regenerate the sample flows: `python src\make_samples.py`.

The raw and processed data are not committed because of their size.

## Docker

```powershell
docker build -t threat-detector .
docker run --rm -p 8000:8000 threat-detector
```

The API is then available at http://127.0.0.1:8000/docs. A `docker-compose.yml` runs the API and dashboard together with `docker compose up --build`.

### Hosted demo (Railway)

Railway builds the same image but runs `start.sh` (set in `railway.json`). It starts the API privately on 127.0.0.1:8000 and the dashboard publicly on Railway's `$PORT`, so one service serves the whole app. GitHub Actions runs the tests on every push, and Railway deploys only commits that pass.

## Limitations

- The dataset was recorded in a lab in 2017 with simulated attacks, and has documented labelling errors.
- Results come from a single random split, which overlaps with training data and probably overstates real-world performance.
- Attack types were collapsed into one class and not evaluated individually.
- The API has no authentication, and the model file is a joblib pickle, which should only be loaded from trusted sources.
- Model predictions are not proof. A human analyst should verify alerts.

See [docs/responsible_ai.md](docs/responsible_ai.md) for the full discussion of false positives and negatives, privacy, bias and human oversight.

## Project structure

```
ai-threat-detector/
├── dashboard/app.py          Streamlit dashboard
├── data/
│   └── samples/              Small sample of flows for demos and tests
├── docs/
│   ├── images/               Screenshots used in this README
│   └── responsible_ai.md     Limitations and responsible AI notes
├── models/                   Saved pipeline and feature names
├── notebooks/                Data cleaning and model training
├── reports/                  Model comparison and evaluation report
├── src/
│   ├── main.py               FastAPI service
│   └── make_samples.py       Builds the sample file
├── tests/test_api.py         Automated API tests
├── Dockerfile
├── railway.json              Railway settings (start command, health check)
├── start.sh                  Runs API + dashboard in one container on Railway
├── docker-compose.yml
├── requirements.txt
└── requirements-app.txt      Minimal dependencies for the container
```

## Built with

Python, pandas, scikit-learn, FastAPI, Pydantic, Streamlit, pytest, Docker.

## Dataset

Sharafaldin, I., Habibi Lashkari, A., and Ghorbani, A. A. (2018). *Toward Generating a New Intrusion Detection Dataset and Intrusion Traffic Characterization.* ICISSP 2018. Dataset provided by the Canadian Institute for Cybersecurity, University of New Brunswick, and downloaded from the link above.
