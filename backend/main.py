"""
main.py — FastAPI application entry point for DeepGuard Detection Backend.

Startup:
  1. Initialize SQLite database tables
  2. Load EfficientNet-B4 detection model
  3. Initialize MTCNN face detector
  4. Start API server

Run:
  uvicorn main:app --host 0.0.0.0 --port 8000 --reload

API Docs:
  http://localhost:8000/docs     (Swagger UI)
  http://localhost:8000/redoc    (ReDoc)
"""

import os
import sys
import time
from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
import secrets

from fastapi import Depends, FastAPI, Header, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from loguru import logger

from config import settings
from database.database import create_tables
from detection.face_detector import get_face_detector
from detection.deepfake_model import get_model_manager
from detection.pipeline import get_pipeline
from api.routes import detection, history, metrics, video, feedback


# ── Logging Setup ──────────────────────────────────────────────────────────────
os.makedirs(Path(settings.LOG_FILE).parent, exist_ok=True)
logger.remove()
logger.add(sys.stderr, level=settings.LOG_LEVEL, format="{time:HH:mm:ss} | {level} | {message}")
logger.add(
    settings.LOG_FILE,
    level="DEBUG",
    rotation="50 MB",
    retention="7 days",
    compression="gz",
)


# ── Application Lifespan ───────────────────────────────────────────────────────

@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Startup: Initialize DB, load models.
    Shutdown: Cleanup resources.
    """
    logger.info("=" * 60)
    logger.info(f"  Starting {settings.APP_NAME} v{settings.APP_VERSION}")
    logger.info("=" * 60)

    # 1. Create database tables
    logger.info("Initializing database...")
    await create_tables()

    # 2. Load face detector (MTCNN)
    logger.info("Loading face detector (MTCNN)...")
    face_detector = get_face_detector()

    # 3. Load deepfake model (EfficientNet-B4)
    logger.info("Loading deepfake detection model (EfficientNet-B4)...")
    model_manager = get_model_manager()
    success = model_manager.load()
    if not success:
        logger.warning("Model load failed — detection will be degraded.")

    # 4. Warm up the pipeline
    logger.info("Warming up detection pipeline...")
    try:
        pipeline = get_pipeline()
        import numpy as np
        from PIL import Image
        import io, base64
        dummy = Image.fromarray(np.zeros((224, 224, 3), dtype=np.uint8))
        buf = io.BytesIO()
        dummy.save(buf, format="JPEG")
        dummy_b64 = base64.b64encode(buf.getvalue()).decode()
        pipeline.analyze_frame(dummy_b64)
        logger.info("Pipeline warmup complete.")
    except Exception as e:
        logger.warning(f"Pipeline warmup failed (non-critical): {e}")

    logger.info("=" * 60)
    logger.info(f"  API ready at http://{settings.HOST}:{settings.PORT}")
    logger.info(f"  Swagger UI: http://localhost:{settings.PORT}/docs")
    logger.info("=" * 60)

    yield  # Application runs here

    logger.info("Shutting down DeepGuard backend...")


# ── FastAPI App ────────────────────────────────────────────────────────────────

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "Real-Time AI-Generated Media Detection System\n\n"
        "Detects deepfake and AI-generated content in video frames "
        "using EfficientNet-B4 fine-tuned on Celeb-DF v2.\n\n"
        "**Research Project** | Engineering Capstone 2024-25"
    ),
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# ── Middleware ──────────────────────────────────────────────────────────────────

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_timing_middleware(request: Request, call_next):
    """Add X-Process-Time header to every response."""
    start = time.perf_counter()
    response = await call_next(request)
    elapsed = (time.perf_counter() - start) * 1000
    response.headers["X-Process-Time-Ms"] = f"{elapsed:.2f}"
    return response


# ── Exception Handlers ─────────────────────────────────────────────────────────

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {exc} | Path: {request.url}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error. Check backend logs."},
    )


# ── Routes ────────────────────────────────────────────────────────────────────

async def require_api_key(x_api_key: str = Header(default="")):
    """Reject requests without the shared API key (backend is publicly reachable)."""
    if not secrets.compare_digest(x_api_key, settings.API_KEY):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or missing API key.")


_auth = [Depends(require_api_key)]
app.include_router(detection.router, dependencies=_auth)
app.include_router(history.router, dependencies=_auth)
app.include_router(metrics.router, dependencies=_auth)
app.include_router(video.router, dependencies=_auth)
app.include_router(feedback.router, dependencies=_auth)


# Serve the built research dashboard (dashboard/dist) from the same origin as the API,
# so one public URL covers both and the browser needs no CORS.
_DASHBOARD_DIST = Path(__file__).resolve().parent.parent / "dashboard" / "dist"
if _DASHBOARD_DIST.is_dir():
    from fastapi.staticfiles import StaticFiles
    app.mount("/dashboard", StaticFiles(directory=_DASHBOARD_DIST, html=True), name="dashboard")


@app.get("/", tags=["Health"])
async def root():
    return {
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "running",
        "docs": "/docs",
        "dashboard": "/dashboard/" if _DASHBOARD_DIST.is_dir() else None,
    }


@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint for Docker/monitoring."""
    import torch
    mgr = get_model_manager()
    return {
        "status": "healthy",
        "model_loaded": mgr.is_loaded,
        "device": "cuda" if torch.cuda.is_available() else "cpu",
        "cuda_version": torch.version.cuda if torch.cuda.is_available() else None,
    }


# ── Entry Point ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        workers=1,                  # Single worker (model is not fork-safe)
        log_level=settings.LOG_LEVEL.lower(),
    )
