FROM node:24.18.0-alpine AS frontend

WORKDIR /app/web/frontend
RUN npm install --global npm@11.18.0
COPY web/frontend/package*.json ./
COPY web/frontend/.npmrc ./
RUN npm ci
COPY web/frontend ./
RUN npm run build

FROM python:3.11-slim

WORKDIR /app
ARG INSTALL_SEMANTIC=false
ARG SEMANTIC_BACKEND=cpu
ENV HOST=0.0.0.0 \
    PORT=8000 \
    RELOAD=false \
    DB_DIR=/data \
    DATA_DIR=/data \
    OUTPUT_DIR=/data/output \
    LOG_DIR=/app/logs \
    LOGS_DIR=/app/logs \
    WRIT_CONFIG_FILE=/data/config/.env.local \
    HF_HOME=/data/huggingface \
    VECTOR_INDEX_DIR=/data/vector_index \
    HOME=/home/writ \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

COPY requirements.txt requirements.lock ./
RUN pip install --no-cache-dir --require-hashes -r requirements.lock

COPY requirements-semantic.txt requirements-semantic-cpu.lock requirements-semantic-cu130.lock ./
RUN case "$INSTALL_SEMANTIC" in \
      true|false) ;; \
      *) echo "INSTALL_SEMANTIC 只能是 true 或 false" >&2; exit 64 ;; \
    esac \
    && case "$SEMANTIC_BACKEND" in \
      cpu|cu130) ;; \
      *) echo "SEMANTIC_BACKEND 只能是 cpu 或 cu130" >&2; exit 64 ;; \
    esac \
    && if [ "$INSTALL_SEMANTIC" = "true" ]; then \
         pip install --no-cache-dir --require-hashes \
           --extra-index-url "https://download.pytorch.org/whl/${SEMANTIC_BACKEND}" \
           -r "requirements-semantic-${SEMANTIC_BACKEND}.lock"; \
       fi

RUN addgroup --system --gid 10001 writ \
    && adduser --system --uid 10001 --ingroup writ --home /home/writ writ

COPY --chown=writ:writ . .
COPY --chown=writ:writ --from=frontend /app/web/frontend/dist /app/web/frontend/dist

RUN mkdir -p /home/writ /data /data/backups /data/config /data/huggingface /data/output /data/vector_index /app/logs \
    && chown -R writ:writ /home/writ /data /app/logs

USER writ

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --retries=3 CMD python -c "import json, urllib.request; data=json.load(urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)); raise SystemExit(0 if data.get('success') else 1)"

CMD ["python", "scripts/start_production.py"]
