# Session manager: Flask sign-in and simulator allocation, served by gunicorn.
FROM python:3.13-slim-trixie

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /srv
COPY requirements.txt ./
RUN pip install --no-cache-dir --requirement requirements.txt

COPY app.py simulators.py store.py ./
COPY templates ./templates

# The database lives in a volume; Docker copies this directory's ownership into a new one.
RUN useradd --system --uid 10001 manager \
    && install -d -o manager -g manager /var/lib/session-manager

USER manager

# One process keeps a single slot-check thread; threads serve the gateway's auth subrequests.
# 32 threads leave room for 15 users' page loads while wrong passwords each hold one for 1 second.
CMD ["gunicorn", "--workers=1", "--threads=32", "--bind=0.0.0.0:8000", "app:app"]
