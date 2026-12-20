FROM python:3.12-slim
WORKDIR /app
COPY requirements-app.txt .
RUN pip install --no-cache-dir -r requirements-app.txt
COPY . .
ENV PYTHONUNBUFFERED=1 API_URL=http://127.0.0.1:8000 BASE_URL_PATH=ai-threat-detector
EXPOSE 8000
# Railway sets PORT: run the API privately plus the public dashboard (start.sh).
# Without PORT (`docker run`, docker-compose): the API only, as before.
CMD ["sh", "-c", "if [ -n \"$PORT\" ]; then exec sh start.sh; else exec uvicorn src.main:app --host 0.0.0.0 --port 8000; fi"]
