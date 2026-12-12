FROM python:3.12-slim-trixie@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016

RUN apt-get update \
    && apt-get upgrade -y \
    && rm -rf /var/lib/apt/lists/*

LABEL org.opencontainers.image.title="Tic-Tac-Toe AI Lab" \
      org.opencontainers.image.source="https://github.com/SzczepanGrela/tic-tac-toe-ai"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY requirements-web.lock ./
RUN python -m pip install --require-hashes -r requirements-web.lock

COPY ai ./ai
COPY game ./game
COPY models ./models
COPY web ./web

ARG RELEASE_REVISION=development
LABEL org.opencontainers.image.revision="${RELEASE_REVISION}"
ENV RELEASE_REVISION="${RELEASE_REVISION}"

RUN useradd --create-home --uid 10001 appuser && chown -R appuser:appuser /app
USER appuser

EXPOSE 8080
STOPSIGNAL SIGTERM
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD ["python", "-m", "web.healthcheck"]

CMD ["python", "-m", "uvicorn", "web.app:app", "--host", "0.0.0.0", "--port", "8080", "--workers", "1", "--proxy-headers"]
