"""
wwKnowing Desktop Launcher
Starts FastAPI backend and opens an Edge WebView2 app window (kiosk-like).
On systems without Edge, falls back to the default browser.
"""
import sys
import os
import time
import threading
import subprocess
import socket

# Import app directly so PyInstaller bundles main.py and all its dependencies
from main import app

PORT = 8000
URL = f"http://127.0.0.1:{PORT}"


def find_free_port():
    """Find an available port if the default is taken."""
    for p in range(PORT, PORT + 100):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if s.connect_ex(("127.0.0.1", p)) != 0:
                return p
    return PORT


def start_server():
    """Run uvicorn with the imported app object."""
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=PORT, log_level="warning")


def wait_for_server(url, timeout=10):
    """Poll until the server responds."""
    import urllib.request
    start = time.time()
    while time.time() - start < timeout:
        try:
            urllib.request.urlopen(url + "/api/health")
            return True
        except Exception:
            time.sleep(0.3)
    return False


def open_edge_appwindow(url):
    """Open Edge in app mode (no toolbar, no tabs, just the page)."""
    # Try Evergreen Edge first
    edge_paths = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ]
    for edge in edge_paths:
        if os.path.exists(edge):
            subprocess.Popen(
                [edge, f"--app={url}", "--new-window",
                 "--disable-extensions", "--disable-sync",
                 "--no-first-run", "--no-default-browser-check"],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            return True
    return False


def main():
    # Switch working directory to the script's location (important for PyInstaller)
    os.chdir(os.path.dirname(os.path.abspath(__file__)))

    # Start server in background thread
    server_thread = threading.Thread(target=start_server, daemon=True)
    server_thread.start()

    # Wait for server readiness
    if not wait_for_server(URL):
        print("Server failed to start", file=sys.stderr)
        sys.exit(1)

    # Open browser
    if not open_edge_appwindow(URL):
        import webbrowser
        webbrowser.open(URL)

    # Keep main thread alive
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()