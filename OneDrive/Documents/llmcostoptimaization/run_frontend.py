"""Frontend & Backend Combined Launcher for Adaptive LLM Routing UI."""
import os
import sys
import time
import subprocess
import webbrowser
import urllib.request
from http.server import HTTPServer, SimpleHTTPRequestHandler
from pathlib import Path

PORT = 3000
BACKEND_PORT = 8000
PROJECT_ROOT = Path(__file__).resolve().parent
FRONTEND_DIR = PROJECT_ROOT / "frontend"
FRONTEND_DIST_DIR = FRONTEND_DIR / "dist"
SERVE_DIR = FRONTEND_DIST_DIR if (FRONTEND_DIST_DIR / "index.html").exists() else FRONTEND_DIR


def is_backend_running() -> bool:
    """Check if FastAPI backend is already responding on port 8000."""
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{BACKEND_PORT}/health", timeout=1.5) as resp:
            return resp.status == 200
    except Exception:
        return False


class FrontendHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(SERVE_DIR), **kwargs)

    def log_message(self, format, *args):
        # Suppress routine static asset access logs to keep terminal clean
        pass


def main():
    backend_proc = None

    # 1. Check or start FastAPI backend
    if not is_backend_running():
        print(f"[LAUNCHER] Starting FastAPI backend on port {BACKEND_PORT}...")
        backend_proc = subprocess.Popen(
            [sys.executable, "run.py"],
            cwd=str(PROJECT_ROOT),
        )

        # Wait for backend to become ready
        for _ in range(15):
            time.sleep(1)
            if is_backend_running():
                print(f"[LAUNCHER] Backend is healthy and ready at http://127.0.0.1:{BACKEND_PORT}")
                break
        else:
            print("[LAUNCHER] Warning: Backend took longer than expected to start.")
    else:
        print(f"[LAUNCHER] Existing backend detected at http://127.0.0.1:{BACKEND_PORT}")

    # 2. Start Frontend static server
    server = HTTPServer(("0.0.0.0", PORT), FrontendHandler)
    url = f"http://localhost:{PORT}"
    print(f"\n========================================================")
    print(f"  Adaptive LLM Routing & Cost Optimization Dashboard")
    print(f"  Frontend UI:  {url}")
    print(f"  Backend API:  http://127.0.0.1:{BACKEND_PORT}")
    print(f"  Swagger Docs: http://127.0.0.1:{BACKEND_PORT}/docs")
    print(f"========================================================\n")
    print("Press Ctrl+C to stop both frontend and backend.")

    try:
        webbrowser.open(url)
    except Exception:
        pass

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[LAUNCHER] Shutting down...")
    finally:
        server.server_close()
        if backend_proc:
            print("[LAUNCHER] Stopping backend process...")
            backend_proc.terminate()
            try:
                backend_proc.wait(timeout=3)
            except subprocess.TimeoutExpired:
                backend_proc.kill()
        print("[LAUNCHER] Done.")


if __name__ == "__main__":
    main()
