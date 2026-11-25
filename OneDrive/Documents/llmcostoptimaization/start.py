"""One-click Launcher for Adaptive LLM Routing System."""
import sys
import time
import threading
import webbrowser
import uvicorn
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def open_browser():
    time.sleep(1.5)
    url = "http://localhost:8000/ui"
    print(f"\n[LAUNCHER] Opening dashboard in your default browser: {url}\n")
    try:
        webbrowser.open(url)
    except Exception:
        pass


def main():
    print("=" * 60)
    print("  Adaptive LLM Routing & Cost Optimization Engine")
    print("=" * 60)
    print("Starting FastAPI Backend & Frontend UI on port 8000...")
    print("Access URLs:")
    print("  -> Web Dashboard:  http://localhost:8000/ui")
    print("  -> API Docs:       http://localhost:8000/docs")
    print("  -> Health Check:   http://localhost:8000/health")
    print("=" * 60)

    # Launch browser in a background thread
    threading.Thread(target=open_browser, daemon=True).start()

    # Run uvicorn server
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)


if __name__ == "__main__":
    main()

