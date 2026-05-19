# Audio Transcription API — CPU Publishing Guide

This document explains how to publish the **Audio Transcription API** on an Ubuntu server using **CPU-only** resources. It assumes your application is the project you shared (FastAPI + Whisper) and that you have the Docker artifacts prepared (`docker/Dockerfile`, `docker/docker-compose.yml`).

## Overview
- Build a CPU-friendly Docker image that includes `ffmpeg` and Python dependencies.
- Use Docker Compose with Traefik for automatic HTTPS (optional).
- Persist `models/`, `uploads/`, and `logs/` as volumes so model downloads and uploads survive restarts.
- Monitor app logs and Prometheus metrics exposed at `/metrics`.

## Prerequisites (Ubuntu)
```bash
# Update and install Docker
sudo apt update
sudo apt install -y ca-certificates curl gnupg lsb-release
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | sudo gpg --dearmor -o /usr/share/keyrings/docker-archive-keyring.gpg
echo   "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/docker-archive-keyring.gpg]   https://download.docker.com/linux/ubuntu $(lsb_release -cs) stable" | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null
sudo apt update
sudo apt install -y docker-ce docker-ce-cli containerd.io
# Enable docker for non-root user (log out/in afterwards)
sudo usermod -aG docker $USER
```

## Files you need in the repo
- `requirements.txt` (updated)
- `docker/Dockerfile` (CPU image)
- `docker/docker-compose.yml` (Traefik + app)
- `.env` (with `DOMAIN`, `API_SECRET_KEY`, `LETSENCRYPT_EMAIL`, `OLLAMA_BASE_URL`)
- Application root files (`main.py`, `index.html`, etc.)

## Build & Deploy (CPU)
```bash
# From repo root (where docker/ is located)
cd docker
cp .env.example .env   # edit .env: set DOMAIN, LETSENCRYPT_EMAIL, API_SECRET_KEY
docker compose up -d --build
```

### Quick checks
```bash
docker compose ps
docker compose logs -f traefik
docker compose logs -f audio-api
curl -k https://<DOMAIN>/health
```

## Behaviour & runtime notes
- Use `device=auto` in requests to let the app pick CPU automatically.
- Keep `/app/models` persisted to avoid re-downloading large Whisper models.
- Logs are written to `logs/app.log` (rotating file) and console.

## Monitoring & metrics
- Prometheus metrics are exposed at `/metrics` (Traefik will route to it).
- Useful metrics: `transcriptions_total`, `transcription_duration_seconds`, `gpu_*` (will be zeros on CPU-only host).

## Troubleshooting (CPU)
- If `ffmpeg` not found: `docker compose exec audio-api which ffmpeg` and `docker compose exec audio-api ffmpeg -version`.
- If Python packages fail to install: check pip output during build; ensure `numpy` wheel installed before heavy packages.
- If OpenAI-Whisper model download fails first time, give it enough disk space and time (models are large).

## Security & production tips
- Use a strong `API_SECRET_KEY`; consider additional auth or rate-limiting.
- Use UFW to allow ports 80/443 only and close others.
- Consider offloading LLM (Ollama) to a separate machine if heavy.

---
