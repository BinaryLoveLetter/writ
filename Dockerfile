FROM node:20-alpine AS frontend

WORKDIR /app/web/frontend
COPY web/frontend/package*.json ./
RUN npm ci
COPY web/frontend ./
RUN npm run build

FROM python:3.11-slim

WORKDIR /app
ENV HOST=0.0.0.0 \
    PORT=8000 \
    RELOAD=false \
    DB_DIR=/data \
    LOG_DIR=/app/logs

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
COPY --from=frontend /app/web/frontend/dist /app/web/frontend/dist

RUN mkdir -p /data /data/backups /app/logs

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --retries=3 CMD python -c "import json, urllib.request; data=json.load(urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)); raise SystemExit(0 if data.get('success') else 1)"

CMD ["python", "scripts/start_production.py"]
