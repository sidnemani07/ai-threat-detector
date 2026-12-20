#!/bin/sh
# Hosted demo (Railway): one container runs both parts.
#   - FastAPI model API on 127.0.0.1:8000 (private, not exposed to the internet)
#   - Streamlit dashboard on $PORT (the public URL)
#   - BASE_URL_PATH serves the dashboard under a path, e.g. sidnemani.com/ai-threat-detector/
set -e
uvicorn src.main:app --host 127.0.0.1 --port 8000 &
# Wait until the model has loaded before starting the dashboard.
for i in $(seq 1 60); do
  python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health')" 2>/dev/null && break
  sleep 1
done
exec streamlit run dashboard/app.py \
  --server.address 0.0.0.0 \
  --server.port "${PORT:-8501}" \
  --server.headless true \
  --browser.gatherUsageStats false \
  --server.baseUrlPath "${BASE_URL_PATH:-}"
