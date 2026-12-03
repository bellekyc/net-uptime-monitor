FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    TARGETS_FILE=/app/config/targets.json \
    DATA_FILE=/app/data/uptime.csv

WORKDIR /app

COPY --chown=10001:10001 src/ ./src/
COPY --chown=10001:10001 config/ ./config/

RUN useradd --system --uid 10001 --create-home monitor \
    && mkdir -p /app/data \
    && chown monitor:monitor /app/data

USER 10001:10001

CMD ["python", "-m", "src.monitor"]