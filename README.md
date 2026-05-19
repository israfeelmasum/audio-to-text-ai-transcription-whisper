<!--
  SEO meta hints for GitHub:
  Keywords: audio transcription api, speech to text, openai whisper, whisper api,
  self-hosted whisper, fastapi whisper, audio to text python, transcribe audio python,
  ollama summary, gpu whisper, cuda speech recognition, docker whisper, multilingual transcription.
-->

<p align="center">
  <img src="docs/hero.svg" alt="Audio Transcription API — AI-powered speech-to-text with OpenAI Whisper, FastAPI, and Ollama LLM" width="100%"/>
</p>

<h1 align="center">🎙️ Audio Transcription API</h1>

<p align="center">
  <strong>Self-hosted speech-to-text REST API.</strong><br/>
  OpenAI <a href="https://github.com/openai/whisper">Whisper</a> + <a href="https://fastapi.tiangolo.com">FastAPI</a> + local <a href="https://ollama.com">Ollama</a> LLM for AI summaries and keyword extraction.<br/>
  Runs on CPU or NVIDIA GPU. 100+ languages. Docker-ready. Prometheus metrics built in.
</p>

<p align="center">
  <a href="#-quick-start"><img alt="Python" src="https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white"/></a>
  <a href="#-quick-start"><img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-0.104-009688?logo=fastapi&logoColor=white"/></a>
  <a href="https://github.com/openai/whisper"><img alt="Whisper" src="https://img.shields.io/badge/OpenAI-Whisper-412991?logo=openai&logoColor=white"/></a>
  <a href="#-docker-deployment"><img alt="Docker" src="https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white"/></a>
  <a href="#-gpu-acceleration"><img alt="CUDA" src="https://img.shields.io/badge/NVIDIA-CUDA-76B900?logo=nvidia&logoColor=white"/></a>
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/License-MIT-yellow.svg"/></a>
  <img alt="Platform" src="https://img.shields.io/badge/Platform-Linux%20%7C%20Windows%20%7C%20macOS-lightgrey"/>
</p>

<p align="center">
  <a href="#-features">Features</a> ·
  <a href="#-quick-start">Quick Start</a> ·
  <a href="#-api-reference">API</a> ·
  <a href="#-docker-deployment">Docker</a> ·
  <a href="#-gpu-acceleration">GPU</a> ·
  <a href="#-screenshots">Screenshots</a>
</p>

---

## ✨ Why this project?

Most "transcription APIs" send your audio to someone else's servers. **This one doesn't.**
Spin it up on your own machine — laptop, server, or GPU box — and you get an OpenAI-compatible speech-to-text endpoint that:

- 🔐 **Keeps audio on your hardware** — no third-party calls, no API quotas, no per-minute billing.
- 🎯 **Punches above its weight** — uses OpenAI's open-weight Whisper models (tiny → large-v3).
- 🌍 **Speaks 100+ languages** — auto-detect or pin a specific language; optional translate-to-English.
- 🧠 **Understands what was said** — pipes the transcript into a local LLM (Llama 3.2, Mistral, Qwen 2.5, Gemma 2) via Ollama for AI-generated summaries and keyword extraction.
- 🚀 **Runs anywhere** — single `main.py`, single Dockerfile, optional GPU image with CUDA.
- 📊 **Production-ready observability** — structured logs, Prometheus `/metrics`, GPU diagnostics endpoint.

---

## 🚀 Features

| Capability | Detail |
| --- | --- |
| **Transcription** | OpenAI Whisper (`tiny`, `base`, `small`, `medium`, `large`, `large-v2`, `large-v3`) |
| **Languages** | 100+ — auto-detect or specify (`en`, `es`, `fr`, `zh`, `ja`, `ar`, `hi`, `bn`, …) |
| **Translation** | Optional `task=translate` to render any input language into English |
| **AI Summary** | Concise / detailed / bullet-points via local Ollama models |
| **Keyword Extraction** | 5–10 topic tags pulled from the transcript by a local LLM |
| **Devices** | `auto` · `cuda` (NVIDIA GPU) · `cpu` — switch per request |
| **File formats** | MP3, WAV, M4A, FLAC, OGG, AAC, WMA (anything `ffmpeg` reads) |
| **Auth** | `X-API-Key` header on every protected route |
| **Web UI** | Drag-and-drop dashboard at `/` (zero install — pure HTML) |
| **Observability** | Rotating-file structured logs · Prometheus metrics · per-GPU memory gauges · `/debug/gpu` |
| **Deployment** | Docker · docker compose · Traefik + Let's Encrypt template |

---

## 📸 Screenshots

<p align="center">
  <img src="docs/screenshot-dashboard.svg" alt="Audio Transcription API web dashboard - drag and drop file upload, Whisper model selector, language and device selectors, AI summary toggle" width="100%"/>
  <em>Dashboard — drag-and-drop upload with full model / language / device controls.</em>
</p>

<p align="center">
  <img src="docs/screenshot-results.svg" alt="Audio Transcription API results screen - detected language, audio duration, processing time, transcription, AI summary, and keyword tags" width="100%"/>
  <em>Results view — transcription, AI summary, and extracted keywords.</em>
</p>

---

## 🧱 Architecture

<p align="center">
  <img src="docs/architecture.svg" alt="Audio Transcription API architecture diagram - browser uploads via Traefik HTTPS proxy to FastAPI, which calls OpenAI Whisper on GPU and Ollama LLM, exposing Prometheus metrics" width="100%"/>
</p>

---

## ⚡ Quick Start

### Requirements

- Python **3.10+**
- [`ffmpeg`](https://ffmpeg.org/download.html) on `PATH` (or set `FFMPEG_PATH`)
- Optional: NVIDIA GPU + CUDA 11.8 / 12.x for GPU acceleration
- Optional: [Ollama](https://ollama.com) running locally if you want AI summaries

### 1. Clone and install

```bash
git clone https://github.com/israfeelmasum/audio-to-text-ai-transcription-whisper.git
cd audio-to-text-ai-transcription-whisper

python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux / macOS
source .venv/bin/activate

pip install --upgrade pip
pip install -r requirements.txt
```

### 2. Configure

```bash
cp .env.example .env
# then edit .env and set a strong API_SECRET_KEY
# (generate one with: python -c "import secrets; print(secrets.token_urlsafe(32))")
```

### 3. Run

```bash
python main.py
# or
uvicorn main:app --host 0.0.0.0 --port 8000
```

Open the dashboard at **http://localhost:8000** and the auto-generated API docs at **http://localhost:8000/docs**.

---

## 📡 API Reference

All transcription endpoints require an `X-API-Key` header matching `API_SECRET_KEY` from your `.env`.

### `POST /api/transcribe`

| Form field | Type | Default | Description |
| --- | --- | --- | --- |
| `audio_file` | file | _required_ | Audio file (MP3, WAV, M4A, FLAC, OGG, AAC) |
| `whisper_model` | string | `base` | `tiny`, `base`, `small`, `medium`, `large`, `large-v2`, `large-v3` |
| `device` | string | `auto` | `auto` / `cuda` / `cpu` |
| `language` | string | _auto_ | ISO 639-1 code, e.g. `en`, `es`, `bn`, `zh` |
| `task` | string | `transcribe` | `transcribe` or `translate` (→ English) |
| `generate_summary` | bool | `false` | Use Ollama to summarise the transcript |
| `summary_model` | string | `llama3.2` | Any Ollama model you've pulled |
| `summary_style` | string | `concise` | `concise`, `detailed`, `bullet_points` |
| `extract_keywords` | bool | `false` | Pull 5–10 keyword tags from the transcript |

#### Example — cURL

```bash
curl -X POST "http://localhost:8000/api/transcribe" \
  -H "X-API-Key: $API_SECRET_KEY" \
  -F "audio_file=@meeting.mp3" \
  -F "whisper_model=base" \
  -F "device=auto" \
  -F "generate_summary=true" \
  -F "extract_keywords=true"
```

#### Example — Python

```python
import requests

with open("meeting.mp3", "rb") as f:
    r = requests.post(
        "http://localhost:8000/api/transcribe",
        headers={"X-API-Key": "your-secret-here"},
        files={"audio_file": f},
        data={
            "whisper_model": "base",
            "device": "auto",
            "generate_summary": "true",
            "extract_keywords": "true",
        },
        timeout=600,
    )
print(r.json())
```

#### Example response

```json
{
  "status": "success",
  "transcription": "Welcome to the Audio Transcription API…",
  "language_detected": "en",
  "duration": 63.4,
  "summary": "A self-hosted speech-to-text service powered by Whisper…",
  "keywords": ["speech-to-text", "Whisper", "self-hosted", "GPU acceleration"],
  "timestamp": "2026-05-19T10:14:33.512412",
  "processing_time": 4.1
}
```

### Utility endpoints

| Method | Path | Description |
| --- | --- | --- |
| `GET`  | `/`           | Web dashboard (HTML) |
| `GET`  | `/health`     | Health, CUDA availability, loaded models, ffmpeg path |
| `GET`  | `/models`     | Supported Whisper models, LLM models, languages, formats |
| `GET`  | `/metrics`    | Prometheus metrics (set `ENABLE_PROMETHEUS=0` to disable) |
| `GET`  | `/debug/gpu`  | Torch + `nvidia-smi` diagnostics |
| `GET`  | `/docs`       | Swagger / OpenAPI docs (FastAPI auto-generated) |

---

## 🐳 Docker Deployment

### CPU image

```bash
cp docker/.env.example docker/.env   # then edit values
docker compose -f docker/docker-compose.yml up -d --build
```

See [README_CPU.md](README_CPU.md) for the full CPU deployment guide (Traefik, Let's Encrypt, persistent volumes).

### GPU image

```bash
# host requires NVIDIA driver + nvidia-container-toolkit
docker build -f docker/Dockerfile.gpu -t audio-transcription-api:gpu-latest .
docker run -d --gpus all \
  --env-file docker/.env \
  -v $PWD/models:/app/models \
  -v $PWD/uploads:/app/uploads \
  -v $PWD/logs:/app/logs \
  -p 8000:8000 \
  audio-transcription-api:gpu-latest
```

See [README_GPU.md](README_GPU.md) for multi-GPU strategies, CUDA tag selection, and one-container-per-GPU patterns.

---

## ⚙️ GPU Acceleration

Whisper inference is **~10–30× faster on a modern NVIDIA GPU** vs CPU. The app auto-detects CUDA:

```bash
curl http://localhost:8000/health
# {"cuda_available": true, "gpus": [{"id": 0, "name": "NVIDIA GeForce RTX 5060 Ti", "memory_total": "16.00 GB"}], ...}
```

Force a specific device per request with `device=cuda` or `device=cpu`. For VRAM-constrained GPUs, prefer `base` / `small` / `medium` over `large-v3`.

---

## 📊 Observability

- **Structured logs** — `logs/app.log` (rotating, 5 MB × 5 files) + console.
- **Prometheus** — scrape `/metrics`:
  - `transcriptions_total{device="cuda"|"cpu"}`
  - `transcription_duration_seconds`
  - `transcription_errors_total`
  - `model_loads_total{model,device}`
  - `gpu_memory_allocated_bytes{gpu_index}`, `gpu_memory_reserved_bytes{gpu_index}`
- **GPU diagnostics** — `GET /debug/gpu` returns torch info + raw `nvidia-smi` output.

---

## 🛡️ Security

See [SECURITY.md](SECURITY.md) for a production hardening checklist and the vulnerability disclosure process. The TL;DR:

1. Set a strong `API_SECRET_KEY` — never use the default.
2. Replace `allow_origins=["*"]` in [main.py](main.py) with your real frontend origin before exposing to the internet.
3. Put the service behind TLS + rate limiting (the bundled Traefik config gets you most of the way).
4. `/metrics` and `/debug/gpu` leak operational detail — firewall or auth-protect them in production.

---

## 🗂️ Project Structure

```
audio-to-text-ai-transcription-whisper/
├─ main.py                # FastAPI app: routes, Whisper, Ollama, metrics
├─ index.html             # Self-contained drag-and-drop dashboard
├─ requirements.txt
├─ .env.example
├─ docker/
│  ├─ Dockerfile          # CPU image (python:3.11-slim + ffmpeg)
│  ├─ Dockerfile.gpu      # GPU image (CUDA 12.x + torch 2.7)
│  ├─ docker-compose.yml  # Traefik + app
│  └─ .env.example
├─ docs/                  # README assets (SVG hero, screenshots, architecture)
├─ logs/                  # Rotating log files (gitignored)
├─ uploads/               # Temp audio (gitignored)
├─ models/                # Whisper weight cache (gitignored)
├─ README_CPU.md          # CPU deployment guide
├─ README_GPU.md          # GPU / multi-GPU deployment guide
├─ SECURITY.md
└─ LICENSE
```

---

## 🛣️ Roadmap

- [ ] Speaker diarization (pyannote integration)
- [ ] SRT / VTT subtitle output
- [ ] Streaming / chunked transcription endpoint
- [ ] WebSocket live transcription
- [ ] Built-in queue + worker pool for long jobs
- [ ] Faster-Whisper backend option (CTranslate2)

PRs welcome — please open an issue first for anything non-trivial.

---

## 🤝 Contributing

1. Fork the repo and create your branch: `git checkout -b feature/my-feature`.
2. Run the app locally and verify your change against the dashboard + `curl`.
3. Open a PR with a clear description and before/after notes.

---

## 📄 License

[MIT](LICENSE) © 2026 Md Israfeel

---

## 🙏 Acknowledgements

- [OpenAI Whisper](https://github.com/openai/whisper) — the model that makes this possible
- [FastAPI](https://fastapi.tiangolo.com) — the API framework
- [Ollama](https://ollama.com) — local LLM runtime
- [Traefik](https://traefik.io) — edge router used in the deployment templates

---

<p align="center">
  <sub>If this project saves you an API bill, consider giving it a ⭐ on GitHub.</sub>
</p>
