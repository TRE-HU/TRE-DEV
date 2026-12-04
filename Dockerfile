# Global Health TRE — Unified Full-Stack Multi-Stage Container
# Builds the React/Vite SPA (with production bundle safeguard) and serves it
# same-origin alongside the FastAPI backend on port 8080 as non-root UID 10001.

FROM node:22-alpine AS frontend-build

WORKDIR /frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci

COPY frontend/ ./

ARG VITE_TRE_ENVIRONMENT=production
ARG VITE_TRE_API_BASE=/api/v1
ARG VITE_TRE_API_CONTRACT=fastapi
ARG VITE_TRE_LOGIN_URL=/api/v1/auth/login
ARG VITE_TRE_CREDENTIALS=same-origin
ARG VITE_TRE_CSRF_COOKIE=tre_csrf

ENV VITE_TRE_ENVIRONMENT=${VITE_TRE_ENVIRONMENT} \
    VITE_TRE_API_BASE=${VITE_TRE_API_BASE} \
    VITE_TRE_API_CONTRACT=${VITE_TRE_API_CONTRACT} \
    VITE_TRE_LOGIN_URL=${VITE_TRE_LOGIN_URL} \
    VITE_TRE_CREDENTIALS=${VITE_TRE_CREDENTIALS} \
    VITE_TRE_CSRF_COOKIE=${VITE_TRE_CSRF_COOKIE}

RUN npm run build && npm run test:production

FROM python:3.13-slim AS runtime

ARG GIT_SHA=unknown
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    TRE_GIT_SHA=${GIT_SHA} \
    TRE_FRONTEND_DIST_DIR=/app/frontend_dist

# Match deploy/tre-app.yaml non-root security context (uid/gid 10001)
RUN groupadd -g 10001 tre && useradd -u 10001 -g 10001 -m -s /sbin/nologin tre

WORKDIR /app
COPY backend/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

COPY backend/app ./app
COPY backend/alembic.ini ./alembic.ini
COPY backend/alembic ./alembic
COPY --from=frontend-build /frontend/dist ./frontend_dist

RUN mkdir -p /tmp/tre_vault /var/lib/tre_vault && chown -R 10001:10001 /app /tmp/tre_vault /var/lib/tre_vault

USER 10001:10001
EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=3s --start-period=15s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/health', timeout=2)" || exit 1

CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port 8080"]
