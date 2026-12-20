# Used by Railway.
FROM python:3.12-slim
WORKDIR /app
COPY requirements-deploy.txt .
RUN pip install --no-cache-dir -r requirements-deploy.txt
COPY . .
ENV PYTHONUNBUFFERED=1 API_URL=http://127.0.0.1:8000
CMD ["sh", "start.sh"]
