FROM python:3.13-slim

ARG GIT_SHA=unknown
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    TRE_GIT_SHA=${GIT_SHA}

# Match deploy/tre-app.yaml non-root security context (uid/gid 10001)
RUN groupadd -g 10001 tre && useradd -u 10001 -g 10001 -m -s /sbin/nologin tre

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY alembic.ini ./alembic.ini
COPY alembic ./alembic
RUN mkdir -p /tmp/tre_vault && chown -R 10001:10001 /app /tmp/tre_vault

USER 10001:10001
EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=3s --start-period=15s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8080/health', timeout=2)" || exit 1

CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port 8080"]
