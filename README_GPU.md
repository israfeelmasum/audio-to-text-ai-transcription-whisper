# Audio Transcription API — GPU Publishing Guide (RTX 5060 Ti)

This document explains how to publish the **Audio Transcription API** to an Ubuntu server with NVIDIA GPUs (e.g. two NVIDIA GeForce RTX 5060 Ti). It covers installing the NVIDIA stack, building a GPU-enabled Docker image, running the container with GPU access, and options for single-container multi-GPU vs one-container-per-GPU.

## Overview
- Install NVIDIA drivers and NVIDIA Container Toolkit on the host.
- Build a GPU Docker image (PyTorch + matching CUDA runtime).
- Run the container with `--gpus` or use Docker Compose device requests for GPU access.
- Optionally run one container per GPU for stable allocation or a single container with access to multiple GPUs.

## Prerequisites (host)
1. Install NVIDIA driver (vendor package or nvidia-driver-### via apt). Verify with `nvidia-smi`:
```bash
nvidia-smi
```
2. Install Docker (same as CPU section).

3. Install NVIDIA Container Toolkit (nvidia-docker2). Minimal example (follow official NVIDIA guide for your distro):
```bash
distribution=$(. /etc/os-release;echo $ID$VERSION_ID)
curl -s -L https://nvidia.github.io/nvidia-docker/gpgkey | sudo apt-key add -
curl -s -L https://nvidia.github.io/nvidia-docker/$distribution/nvidia-docker.list | sudo tee /etc/apt/sources.list.d/nvidia-docker.list
sudo apt update
sudo apt install -y nvidia-docker2
sudo systemctl restart docker
```

Verify `nvidia-smi` inside a container:
```bash
docker run --rm --gpus all nvidia/cuda:12.1.0-base-ubuntu22.04 nvidia-smi
```

## Choose the correct CUDA base image for PyTorch
To avoid driver/CUDA mismatch, check the host `nvidia-smi` output and pick a PyTorch image whose CUDA version is compatible. Example (safe default for many drivers):
```
pytorch/pytorch:2.2.0-cuda11.8-cudnn8-runtime
```
If in doubt, paste `nvidia-smi` output and choose a matching tag.

For RTX 5060 Ti, using CUDA 11.8 or CUDA 12.x images depending on driver is typical. If you can provide host `nvidia-smi` output, pick exact tag.

## docker/Dockerfile.gpu (concept)
- Base on `pytorch/pytorch:<tag>` that matches host.
- Install `ffmpeg`, `libsndfile1`, and `requirements.txt` (same deps).
- Copy app and expose port 8000.

(You can use the provided `docker/Dockerfile.gpu` template or ask me to generate one for your host once you share `nvidia-smi` output.)

## Build GPU image
```bash
# from repo root
docker build -f docker/Dockerfile.gpu -t audio-transcription-api:gpu-latest .
```

## Run GPU container (single container that can use all GPUs)
```bash
docker run -d --name audio-api-gpu --gpus all   -e API_SECRET_KEY="..."   -e OLLAMA_BASE_URL="http://127.0.0.1:11434"   -v /srv/audio/models:/app/models   -v /srv/audio/uploads:/app/uploads   -v /srv/audio/logs:/app/logs   -p 8000:8000   audio-transcription-api:gpu-latest
```

## Run one container per GPU (recommended for stable allocation)
```bash
# GPU 0 container
docker run -d --name audio-api-gpu0 --gpus '"device=0"'   -e CUDA_VISIBLE_DEVICES=0   ...   audio-transcription-api:gpu-latest

# GPU 1 container
docker run -d --name audio-api-gpu1 --gpus '"device=1"'   -e CUDA_VISIBLE_DEVICES=1   ...   audio-transcription-api:gpu-latest
```

Use a simple load balancer/queue or Traefik to route inference requests to containers. One-container-per-GPU is simple and avoids complex runtime GPU assignment.

## Docker Compose (GPU)
Compose file can include `device_requests` (Docker Compose v1.28+/Compose V2 may support it). Example service snippet:
```yaml
device_requests:
  - driver: nvidia
    count: all
    capabilities: ["gpu"]
environment:
  - CUDA_VISIBLE_DEVICES=0
```

But many teams prefer `docker run --gpus` for control.

## Device selection inside app
Your app supports `device` in the API (`auto`, `cuda`, `cpu`). Best practices:
- Use `device=auto` for automatic GPU when available.
- Use `device=cpu` in requests that should run on CPU even if GPU is present.
- For multi-GPU hosts and one-container-per-GPU: call the service whose container is pinned to the desired GPU.

## Monitoring & metrics
- Use `/debug/gpu` to get Torch/CUDA diagnostics and `nvidia-smi` output.
- Prometheus metrics: watch `transcriptions_total{device="cuda"}` and per-GPU `gpu_memory_*` gauges.
- Use `nvidia-smi --query-gpu=utilization.gpu,memory.used,memory.total --format=csv` periodically for host-level metrics.

## Common issues & troubleshooting
- **CUDA driver mismatch**: error like "CUDA driver version is insufficient". Fix: select a PyTorch base image with a CUDA runtime compatible with host driver or update host driver.
- **Container doesn't see GPU**: ensure `nvidia-docker2` installed and `docker run --gpus all` used.
- **Out of memory during model load**: prefer one-container-per-GPU or use smaller Whisper models (tiny/base) on GPU with constrained memory.
- **Whisper model size**: `large`/`large-v2` models require lots of VRAM; prefer `base/small/medium` if VRAM is limited.

## Example deployment scripts
- `deploy_gpu_single.sh` — detects GPUs and starts a single container with `--gpus all`.
- `deploy_gpu_per_gpu.sh` — starts one container per GPU, each pinned to a single GPU (0,1,...). Use `CUDA_VISIBLE_DEVICES` per container.

## Security & production recommendations
- Keep `models` on a persisted volume with correct permissions.
- Use Traefik + Let's Encrypt for TLS and a firewall to protect other ports.
- Monitor GPU health and set up alerts for memory pressure / high latency.

---
