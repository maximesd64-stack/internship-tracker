# 1. Build the React app.
FROM node:22-slim AS frontend
WORKDIR /frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend ./
RUN npm run build

# 2. One Python process serves the API and the built app.
FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    TRACKER_DB=/data/tracker.db \
    TRACKER_STATIC_DIR=/app/static
WORKDIR /app
COPY backend/pyproject.toml backend/README.md ./
COPY backend/src ./src
RUN pip install . \
    && useradd --create-home --uid 1000 app \
    && mkdir -p /data && chown app /data
COPY --from=frontend /frontend/dist ./static

USER app
VOLUME ["/data"]
EXPOSE 8000
HEALTHCHECK CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health')"
CMD ["uvicorn", "tracker.api:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
