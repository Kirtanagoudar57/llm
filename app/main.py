import sys
import os
import time
import logging
from pathlib import Path

# Ensure project root directory is in sys.path so running `python app/main.py` directly works seamlessly
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from app.config.settings import get_settings
from app.api.endpoints import router as api_router
from app.api.auth import router as auth_router

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("adaptive_routing")

settings = get_settings()

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Intelligent LLM model routing and cost optimization system based on prompt complexity.",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS configuration for frontend web client (supports both hosted http and file:// origins)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# HTTP Request Logging Middleware for terminal visibility
@app.middleware("http")
async def log_requests_middleware(request, call_next):
    start_t = time.perf_counter()
    client_ip = request.client.host if request.client else "unknown"
    logger.info(f">> [HTTP] {request.method} {request.url.path} (from {client_ip})")
    response = await call_next(request)
    duration = time.perf_counter() - start_t
    logger.info(f"<< [HTTP] {request.method} {request.url.path} -> Status {response.status_code} ({duration:.3f}s)")
    return response

# Include core API routes
app.include_router(auth_router)
app.include_router(api_router)

# Mount frontend static files and root asset routes (supports built React app in frontend/dist)
frontend_dir = Path(__file__).resolve().parent.parent / "frontend"
frontend_dist_dir = frontend_dir / "dist"
active_frontend_dir = frontend_dist_dir if (frontend_dist_dir / "index.html").exists() else frontend_dir

if active_frontend_dir.exists():
    @app.api_route("/ui", methods=["GET", "POST", "HEAD"], include_in_schema=False)
    @app.api_route("/ui/", methods=["GET", "POST", "HEAD"], include_in_schema=False)
    async def serve_ui():
        index_file = active_frontend_dir / "index.html"
        if index_file.exists():
            return FileResponse(index_file)
        return {"error": "Frontend index.html not found"}

    assets_dir = active_frontend_dir / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.api_route("/style.css", methods=["GET", "HEAD"], include_in_schema=False)
    async def serve_css():
        css_file = active_frontend_dir / "style.css"
        if css_file.exists():
            return FileResponse(css_file, media_type="text/css")
        return FileResponse(frontend_dir / "style.css", media_type="text/css")

    @app.api_route("/script.js", methods=["GET", "HEAD"], include_in_schema=False)
    async def serve_js():
        js_file = active_frontend_dir / "script.js"
        if js_file.exists():
            return FileResponse(js_file, media_type="application/javascript")
        return FileResponse(frontend_dir / "script.js", media_type="application/javascript")

    app.mount("/static", StaticFiles(directory=str(active_frontend_dir)), name="static")
else:
    logger.warning(f"Frontend directory not found at {frontend_dir}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)

