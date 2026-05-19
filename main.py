"""Audio Transcription API - Simple Single File Backend
Complete FastAPI application with Whisper + Ollama LLM
(Enhanced with structured logging, Prometheus metrics, and GPU debug)
"""

import utils.transport
import utils.session
from fastapi import FastAPI, File, UploadFile, Form, HTTPException, Header, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse
from pydantic import BaseModel
from typing import Optional, List
import whisper
import torch
import os
import tempfile
import shutil
from datetime import datetime
import requests
from pathlib import Path
import subprocess
import getpass
import logging
from logging.handlers import RotatingFileHandler
import uuid
import time
from prometheus_client import Counter, Gauge, Histogram, generate_latest, CONTENT_TYPE_LATEST

# ============================================================================ #
# CONFIGURATION
# ============================================================================ #
API_SECRET_KEY = os.getenv("API_SECRET_KEY", "change-me-in-env")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
UPLOAD_DIR = "uploads"
MODEL_CACHE_DIR = "models"
LOG_DIR = "logs"
FFMPEG_PATH_ENV = os.getenv("FFMPEG_PATH", None)
ENABLE_PROMETHEUS = os.getenv("ENABLE_PROMETHEUS", "1") == "1"

# Create directories
for dir_path in [UPLOAD_DIR, MODEL_CACHE_DIR, LOG_DIR]:
    Path(dir_path).mkdir(exist_ok=True)

# ============================================================================ #
# LOGGING SETUP
# ============================================================================ #
logger = logging.getLogger("audio_transcription_api")
logger.setLevel(logging.INFO)

# Console handler (stream)
console_handler = logging.StreamHandler()
console_handler.setLevel(logging.INFO)
console_formatter = logging.Formatter(
    "%(asctime)s %(levelname)s %(name)s %(message)s"
)
console_handler.setFormatter(console_formatter)
logger.addHandler(console_handler)

# Rotating file handler
file_handler = RotatingFileHandler(
    filename=os.path.join(LOG_DIR, "app.log"),
    maxBytes=5 * 1024 * 1024,
    backupCount=5,
)
file_handler.setLevel(logging.INFO)
file_handler.setFormatter(console_formatter)
logger.addHandler(file_handler)

# ============================================================================ #
# PROMETHEUS METRICS
# ============================================================================ #
transcriptions_total = Counter("transcriptions_total", "Total transcriptions", ["device"])
transcription_errors_total = Counter("transcription_errors_total", "Total transcription errors")
model_loads_total = Counter("model_loads_total", "Whisper model loads", ["model", "device"])
transcription_duration_seconds = Histogram("transcription_duration_seconds", "Transcription duration seconds", ["device"])
gpu_memory_allocated_bytes = Gauge("gpu_memory_allocated_bytes", "GPU memory currently allocated (bytes)", ["gpu_index"])
gpu_memory_reserved_bytes = Gauge("gpu_memory_reserved_bytes", "GPU memory reserved (bytes)", ["gpu_index"])

# ============================================================================ #
# FFMPEG DISCOVERY + DIAGNOSTICS
# ============================================================================ #
def find_ffmpeg_on_path() -> Optional[str]:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    return None

def common_windows_ffmpeg_folders():
    user = getpass.getuser()
    candidates = [
        FFMPEG_PATH_ENV,
        os.path.join(os.environ.get("USERPROFILE", ""), "tools", "ffmpeg", "bin"),
        os.path.join(r"C:\tools\ffmpeg\bin"),
        os.path.join(os.environ.get("ProgramFiles", r"C:\Program Files"), "ffmpeg", "bin"),
        os.path.join(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"), "ffmpeg", "bin"),
    ]
    for c in candidates:
        if not c:
            continue
        yield c

def ensure_ffmpeg_on_path():
    existing = find_ffmpeg_on_path()
    if existing:
        logger.info(f"[startup] ffmpeg found on PATH: {existing}")
        return existing

    tried = []
    for folder in common_windows_ffmpeg_folders():
        if not folder:
            continue
        tried.append(folder)
        candidate = os.path.join(folder, "ffmpeg.exe") if os.name == "nt" else os.path.join(folder, "ffmpeg")
        if os.path.exists(candidate) and os.access(candidate, os.X_OK):
            os.environ["PATH"] = folder + os.pathsep + os.environ.get("PATH", "")
            logger.info(f"[startup] Added ffmpeg folder to PATH: {folder} (found {candidate})")
            return candidate

    logger.warning("[startup] ffmpeg NOT found on PATH. Tried locations: %s", tried)
    return None

_ffmpeg_path_detected = ensure_ffmpeg_on_path()

# ============================================================================ #
# FASTAPI APP
# ============================================================================ #
app = FastAPI(title="Audio Transcription API", description="AI-powered audio transcription with Whisper and LLM", version="1.0.0")

# CORS
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

# ============================================================================ #
# MODELS & SCHEMAS
# ============================================================================ #
class TranscriptionResponse(BaseModel):
    status: str
    transcription: str
    language_detected: Optional[str]
    duration: float
    summary: Optional[str] = None
    keywords: Optional[List[str]] = None
    timestamp: str
    processing_time: float

# ============================================================================ #
# GLOBAL STATE
# ============================================================================ #
whisper_models = {}

LANGUAGES = { "auto": "Auto-detect", "en": "English", "es": "Spanish", "fr": "French", "de": "German", "it": "Italian", "pt": "Portuguese", "nl": "Dutch", "pl": "Polish", "ru": "Russian", "zh": "Chinese", "ja": "Japanese", "ko": "Korean", "ar": "Arabic", "hi": "Hindi", "bn": "Bengali", "tr": "Turkish", "vi": "Vietnamese", "th": "Thai", "id": "Indonesian" }

# ============================================================================ #
# HELPERS
# ============================================================================ #
def verify_api_key(x_api_key: str = Header(...)):
    if x_api_key != API_SECRET_KEY:
        logger.warning("Invalid API key attempt")
        raise HTTPException(status_code=403, detail="Invalid API key")
    return x_api_key

def get_device(device_choice: str) -> str:
    if device_choice == "auto":
        return "cuda" if torch.cuda.is_available() else "cpu"
    elif device_choice == "cuda" and not torch.cuda.is_available():
        return "cpu"
    return device_choice

def log_gpu_snapshot():
    """Update GPU gauges and return a summary dict for logging"""
    info = {"cuda_available": torch.cuda.is_available(), "devices": []}
    if not torch.cuda.is_available():
        return info
    try:
        for i in range(torch.cuda.device_count()):
            allocated = torch.cuda.memory_allocated(i)
            reserved = torch.cuda.memory_reserved(i)
            gpu_memory_allocated_bytes.labels(gpu_index=str(i)).set(int(allocated))
            gpu_memory_reserved_bytes.labels(gpu_index=str(i)).set(int(reserved))
            info["devices"].append({
                "index": i,
                "name": torch.cuda.get_device_name(i),
                "allocated_bytes": int(allocated),
                "reserved_bytes": int(reserved)
            })
    except Exception as e:
        logger.exception("Error while collecting torch.cuda stats: %s", e)
    return info

def load_whisper_model(model_name: str, device: str):
    cache_key = f"{model_name}_{device}"
    if cache_key not in whisper_models:
        logger.info("Loading Whisper model: %s on %s", model_name, device)
        start = time.time()
        whisper_models[cache_key] = whisper.load_model(model_name, device=device)
        elapsed = time.time() - start
        logger.info("Loaded model %s on %s in %.2fs", model_name, device, elapsed)
        # metrics
        model_loads_total.labels(model=model_name, device=device).inc()
    return whisper_models[cache_key]

def generate_summary_ollama(text: str, model: str, style: str) -> Optional[str]:
    try:
        style_prompts = {
            "concise": "Provide a concise 2-3 sentence summary:",
            "detailed": "Provide a detailed summary covering all main points:",
            "bullet_points": "Summarize as bullet points:"
        }
        prompt = f"{style_prompts.get(style,'Provide a concise summary:')}\n\n{text}"
        response = requests.post(f"{OLLAMA_BASE_URL}/api/generate", json={"model": model, "prompt": prompt, "stream": False}, timeout=60)
        if response.status_code == 200:
            return response.json().get("response")
        logger.warning("Ollama summary non-200: %s", response.status_code)
        return None
    except Exception as e:
        logger.exception("Summary error: %s", e)
        return None

def extract_keywords_ollama(text: str, model: str) -> List[str]:
    try:
        prompt = f"Extract 5-10 key keywords or phrases from this text. Return only keywords separated by commas:\n\n{text}"
        response = requests.post(f"{OLLAMA_BASE_URL}/api/generate", json={"model": model, "prompt": prompt, "stream": False}, timeout=30)
        if response.status_code == 200:
            keywords_text = response.json().get("response","")
            return [k.strip() for k in keywords_text.split(",") if k.strip()]
        return []
    except Exception as e:
        logger.exception("Keywords error: %s", e)
        return []

# ============================================================================ #
# MIDDLEWARE: request logging
# ============================================================================ #
@app.middleware("http")
async def log_requests(request: Request, call_next):
    request_id = str(uuid.uuid4())
    start = time.time()
    method = request.method
    path = request.url.path
    logger.info("request_start request_id=%s method=%s path=%s", request_id, method, path)
    try:
        response = await call_next(request)
        status_code = response.status_code
        return response
    except Exception as e:
        status_code = 500
        logger.exception("request_error request_id=%s method=%s path=%s error=%s", request_id, method, path, e)
        raise
    finally:
        duration = time.time() - start
        logger.info("request_end request_id=%s method=%s path=%s status=%s duration=%.3fs", request_id, method, path, status_code, duration)

# ============================================================================ #
# API ENDPOINTS
# ============================================================================ #
@app.get("/", response_class=HTMLResponse)
async def read_root():
    try:
        html_file = Path(__file__).parent / "index.html"
        with open(html_file, "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read())
    except FileNotFoundError:
        return HTMLResponse(content="<h1>Dashboard not found</h1><p>Please ensure index.html is present</p>", status_code=404)

@app.get("/health")
async def health_check():
    cuda_available = torch.cuda.is_available()
    gpu_info = []
    if cuda_available:
        for i in range(torch.cuda.device_count()):
            try:
                gpu_info.append({
                    "id": i,
                    "name": torch.cuda.get_device_name(i),
                    "memory_total": f"{torch.cuda.get_device_properties(i).total_memory / 1024**3:.2f} GB"
                })
            except Exception as e:
                logger.exception("Error reading GPU properties: %s", e)
    ffmpeg_info = shutil.which("ffmpeg") or _ffmpeg_path_detected or "not-found"
    return {"status": "healthy", "cuda_available": cuda_available, "gpus": gpu_info, "loaded_models": list(whisper_models.keys()), "ollama_url": OLLAMA_BASE_URL, "ffmpeg": ffmpeg_info}

@app.get("/models")
async def list_models():
    return {"whisper_models": ["tiny", "base", "small", "medium", "large", "large-v2", "large-v3"], "llm_models": ["llama3.2", "mistral", "qwen2.5", "gemma2"], "languages": LANGUAGES, "supported_formats": ["mp3", "wav", "m4a", "flac", "ogg", "aac", "wma"]}

@app.get("/metrics")
def metrics():
    if not ENABLE_PROMETHEUS:
        return PlainTextResponse("Prometheus metrics disabled", status_code=404)
    data = generate_latest()
    return Response(content=data, media_type=CONTENT_TYPE_LATEST)

@app.get("/debug/gpu")
def debug_gpu():
    """Returns GPU/Torch diagnostics and nvidia-smi output if present"""
    info = {"cuda_available": torch.cuda.is_available(), "torch_version": torch.__version__}
    if torch.cuda.is_available():
        try:
            info["device_count"] = torch.cuda.device_count()
            info["devices"] = []
            for i in range(torch.cuda.device_count()):
                info["devices"].append({
                    "index": i,
                    "name": torch.cuda.get_device_name(i),
                    "allocated_bytes": int(torch.cuda.memory_allocated(i)),
                    "reserved_bytes": int(torch.cuda.memory_reserved(i))
                })
        except Exception as e:
            logger.exception("Error collecting torch.cuda info: %s", e)
    # try nvidia-smi if available
    try:
        rc = subprocess.run(["nvidia-smi", "-L"], capture_output=True, text=True, check=False)
        info["nvidia_smi_list"] = rc.stdout.strip()
        rc2 = subprocess.run(["nvidia-smi"], capture_output=True, text=True, check=False)
        info["nvidia_smi_full"] = rc2.stdout.strip()
    except FileNotFoundError:
        info["nvidia_smi"] = "nvidia-smi not found"
    except Exception as e:
        info["nvidia_smi_error"] = str(e)
    return JSONResponse(content=info)

@app.post("/api/transcribe", response_model=TranscriptionResponse)
async def transcribe_audio(
    audio_file: UploadFile = File(...),
    whisper_model: str = Form("base"),
    device: str = Form("auto"),
    language: Optional[str] = Form(None),
    task: str = Form("transcribe"),
    generate_summary: bool = Form(False),
    summary_model: str = Form("llama3.2"),
    summary_style: str = Form("concise"),
    extract_keywords: bool = Form(False),
    x_api_key: str = Header(...)
):
    verify_api_key(x_api_key)
    request_id = str(uuid.uuid4())
    start_time = datetime.now()
    temp_file_path = None
    chosen_device = get_device(device)
    logger.info("transcription_request request_id=%s model=%s requested_device=%s", request_id, whisper_model, device)

    try:
        # Save uploaded file
        file_extension = os.path.splitext(audio_file.filename)[1] or ".wav"
        with tempfile.NamedTemporaryFile(delete=False, suffix=file_extension, dir=UPLOAD_DIR) as tmp_file:
            shutil.copyfileobj(audio_file.file, tmp_file)
            temp_file_path = tmp_file.name

        logger.info("file_saved request_id=%s path=%s size=%d", request_id, temp_file_path, os.path.getsize(temp_file_path))

        # Ensure ffmpeg available
        ffmpeg_binary = shutil.which("ffmpeg") or _ffmpeg_path_detected
        if not ffmpeg_binary:
            transcription_errors_total.inc()
            raise HTTPException(status_code=500, detail="ffmpeg not found. Install or set FFMPEG_PATH")

        logger.info("ffmpeg_used request_id=%s ffmpeg=%s", request_id, ffmpeg_binary)

        # Device & model
        processing_device = chosen_device
        logger.info("processing_device request_id=%s device=%s cuda_available=%s", request_id, processing_device, torch.cuda.is_available())

        # Log GPU snapshot before model load
        pre_model_gpu = log_gpu_snapshot()
        logger.info("gpu_snapshot_before_model_load request_id=%s %s", request_id, pre_model_gpu)

        # Load model
        model = load_whisper_model(whisper_model, processing_device)

        # Log GPU snapshot after model load
        post_model_gpu = log_gpu_snapshot()
        logger.info("gpu_snapshot_after_model_load request_id=%s %s", request_id, post_model_gpu)

        transcribe_options = {"task": task, "fp16": (processing_device == "cuda")}
        if language and language != "auto":
            transcribe_options["language"] = language

        # Transcribe (measure time)
        trans_start = time.time()
        try:
            result = model.transcribe(temp_file_path, **transcribe_options)
        except FileNotFoundError as e:
            transcription_errors_total.inc()
            ffprobe_info = shutil.which("ffprobe")
            which_ffmpeg = shutil.which("ffmpeg") or _ffmpeg_path_detected
            msg = str(e)
            logger.exception("transcription_exe_missing request_id=%s msg=%s", request_id, msg)
            raise HTTPException(status_code=500, detail=(f"External binary not found: {msg}. ffmpeg={which_ffmpeg} ffprobe={ffprobe_info}"))
        except Exception as e:
            transcription_errors_total.inc()
            logger.exception("transcription_error request_id=%s error=%s", request_id, e)
            raise HTTPException(status_code=500, detail=f"Transcription engine error: {type(e).__name__}: {str(e)}")
        trans_end = time.time()

        transcription_text = result.get("text","").strip()
        detected_language = result.get("language", "unknown")
        duration = result.get("duration", 0)
        processing_time = (datetime.now() - start_time).total_seconds()

        # Post-transcription GPU snapshot
        post_trans_gpu = log_gpu_snapshot()
        logger.info("gpu_snapshot_after_transcription request_id=%s %s", request_id, post_trans_gpu)

        # Metrics
        device_label = "cuda" if (processing_device == "cuda" and torch.cuda.is_available()) else "cpu"
        transcriptions_total.labels(device=device_label).inc()
        transcription_duration_seconds.labels(device=device_label).observe(trans_end - trans_start)

        # Summary / keywords
        summary = None
        if generate_summary and transcription_text:
            summary = generate_summary_ollama(transcription_text, summary_model, summary_style)
        keywords = None
        if extract_keywords and transcription_text:
            keywords = extract_keywords_ollama(transcription_text, summary_model)

        logger.info("transcription_completed request_id=%s device=%s duration_sec=%.3f processing_time=%.3f text_len=%d", request_id, device_label, trans_end - trans_start, processing_time, len(transcription_text))

        return TranscriptionResponse(status="success", transcription=transcription_text, language_detected=detected_language, duration=duration, summary=summary, keywords=keywords, timestamp=datetime.now().isoformat(), processing_time=processing_time)

    finally:
        # Clean up temp file
        if temp_file_path and os.path.exists(temp_file_path):
            try:
                os.unlink(temp_file_path)
                logger.debug("cleaned_temp_file request_id=%s path=%s", request_id, temp_file_path)
            except Exception:
                logger.exception("failed_cleanup_temp request_id=%s path=%s", request_id, temp_file_path)

# ============================================================================ #
# RUN SERVER
# ============================================================================ #
if __name__ == "__main__":
    import uvicorn
    logger.info("=" * 60)
    logger.info("🎙️  Audio Transcription API - Observability Enabled")
    logger.info("📡 Server: http://localhost:8000")
    logger.info("📖 API Docs: http://localhost:8000/docs")
    logger.info("🔑 API Key: %s", "***" if API_SECRET_KEY else "(not set)")
    logger.info("🤖 Ollama: %s", OLLAMA_BASE_URL)
    logger.info("💻 CUDA Available: %s", torch.cuda.is_available())
    # initial GPU snapshot
    snapshot = log_gpu_snapshot()
    logger.info("Initial GPU snapshot: %s", snapshot)
    logger.info("=" * 60)
    uvicorn.run(app, host="0.0.0.0", port=8000)
