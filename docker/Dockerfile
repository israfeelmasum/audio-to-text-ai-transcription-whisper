# docker/Dockerfile  (CPU - updated)
FROM python:3.11-slim

ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Install system deps (use libopenblas instead of libatlas)
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
    build-essential \
    gfortran \
    git \
    ffmpeg \
    libsndfile1 \
    libsndfile1-dev \
    libopenblas-dev \
    libblas-dev \
    liblapack-dev \
    wget \
    ca-certificates \
    pkg-config \
    libasound2 \
    python3-dev \
  && rm -rf /var/lib/apt/lists/*

# Copy requirements (cached layer)
COPY requirements.txt /app/requirements.txt

# Pin setuptools<71 to keep pkg_resources (needed by openai-whisper==20231117)
RUN python -m pip install --no-cache-dir --upgrade pip "setuptools<71" wheel  && python -m pip install --no-cache-dir numpy==1.24.3  && python -m pip install --no-cache-dir --no-build-isolation openai-whisper==20231117  && grep -v "openai-whisper" /app/requirements.txt > /tmp/req_no_whisper.txt  && python -m pip install --no-cache-dir -r /tmp/req_no_whisper.txt

# Copy application code into the image
COPY . /app

# Ensure runtime folders exist
RUN mkdir -p /app/uploads /app/models /app/logs \
 && chmod -R 755 /app

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers"]
