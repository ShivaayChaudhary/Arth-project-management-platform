FROM node:22-alpine AS frontend
WORKDIR /build
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/index.html frontend/vite.config.js ./
COPY frontend/src ./src
COPY frontend/public ./public
RUN VITE_API_BASE_URL=/api npm run build

FROM python:3.12-slim AS dependencies
COPY backend/requirements.txt /tmp/requirements.txt
RUN python -m venv /opt/venv \
    && /opt/venv/bin/pip install --no-cache-dir -r /tmp/requirements.txt

FROM python:3.12-slim
ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    ARTH_FRONTEND_DIST=/app/frontend-dist
WORKDIR /app
RUN groupadd --system arth && useradd --system --gid arth --no-create-home arth
COPY --from=dependencies /opt/venv /opt/venv
COPY --from=frontend /build/dist /app/frontend-dist
COPY backend/alembic.ini backend/container_start.py ./
COPY backend/alembic ./alembic
COPY backend/app ./app
COPY backend/config ./config
USER arth
EXPOSE 10000
ENTRYPOINT ["python", "container_start.py"]
CMD ["sh", "-c", "exec uvicorn app.hosted:app --host 0.0.0.0 --port \"${PORT:-10000}\""]
