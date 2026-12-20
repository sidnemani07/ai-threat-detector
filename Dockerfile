FROM python:3.12-slim
WORKDIR /app
COPY requirements-app.txt .
RUN pip install --no-cache-dir -r requirements-app.txt
COPY . .
ENV PYTHONUNBUFFERED=1 API_URL=http://127.0.0.1:8000
EXPOSE 8000
# Default: the API only (used by `docker run` and docker-compose).
# Railway overrides this with `sh start.sh` in railway.json.
CMD ["uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000"]
