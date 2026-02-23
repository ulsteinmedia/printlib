from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
import logging

from .config import settings
from .database import init_db
from .job_queue import job_queue
from .job_handlers import register_all_handlers
from .api import repos, items, print as print_api, jobs, items_files, items_merge

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.log_level),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events"""
    # Startup
    logger.info("Starting PrintLib backend...")

    # Initialize database
    init_db()
    logger.info("Database initialized")

    # Register job handlers
    register_all_handlers(job_queue)

    # Start job queue
    job_queue.start()
    logger.info("Job queue started")

    yield

    # Shutdown
    logger.info("Shutting down PrintLib backend...")
    job_queue.stop()
    logger.info("Job queue stopped")


# Create FastAPI app
app = FastAPI(
    title="PrintLib API",
    description="Git-backed 3D Print Library API",
    version="1.0.0",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Health check endpoint (must be defined before StaticFiles mount)
@app.get("/health")
def health():
    """Health check endpoint"""
    return {"status": "ok"}

# API root info endpoint
@app.get("/api")
def api_root():
    """API root endpoint"""
    return {
        "message": "PrintLib API",
        "version": "1.0.0",
        "docs": "/docs"
    }

# Ingress info endpoint for frontend
@app.get("/api/ingress-info")
def ingress_info():
    """Return ingress path info for frontend routing"""
    import os
    # Home Assistant sets SUPERVISOR_TOKEN when running as addon
    # We can detect if we're running under Ingress
    is_addon = os.getenv("SUPERVISOR_TOKEN") is not None

    return {
        "ingress_path": "/hassio/ingress/local_printlib" if is_addon else "",
        "is_addon": is_addon
    }

# Include API routers (all under /api prefix)
app.include_router(repos.router)
app.include_router(items.router)
app.include_router(items_files.router)
app.include_router(items_merge.router)
app.include_router(print_api.router)
app.include_router(jobs.router)

# Serve frontend static files LAST (catch-all for /)
# This will be used in production/add-on
from pathlib import Path
frontend_dist = Path(__file__).parent.parent / "frontend" / "dist"
if frontend_dist.exists() and (frontend_dist / "index.html").exists():
    logger.info(f"Serving frontend from {frontend_dist}")
    app.mount("/", StaticFiles(directory=str(frontend_dist), html=True), name="frontend")
else:
    logger.warning("Frontend dist directory not found, serving API only")
