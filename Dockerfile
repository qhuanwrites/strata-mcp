FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY server.py server_local.py ./

# Self-contained server: talks to a Solana RPC node directly, no hosted API.
CMD ["python", "server_local.py"]
