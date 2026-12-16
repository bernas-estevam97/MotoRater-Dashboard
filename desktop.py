"""MotoRater Dashboard as a desktop app: runs Streamlit in the background and shows it in its own window.

Start it with Launch_Desktop.bat (Windows) or: python desktop.py
"""
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

import psutil
import webview

APP_DIR = Path(__file__).resolve().parent
LOG = Path(tempfile.gettempdir()) / "motorater_desktop.log"   # the app folder may be read-only once installed
PAGE = "<body style='font-family:sans-serif;display:grid;place-items:center;height:90vh;color:#444'><p>{}</p></body>"


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def start_server(port, log):
    return subprocess.Popen(
        [sys.executable, "-m", "streamlit", "run", "main.py", "--server.port", str(port),
         "--server.address", "127.0.0.1",   # this computer only
         "--server.headless", "true", "--browser.gatherUsageStats", "false"],
        cwd=APP_DIR, stdout=log, stderr=log, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def wait_ready(server, url, timeout=120):
    end = time.time() + timeout
    while time.time() < end and server.poll() is None:
        try:
            urllib.request.urlopen(f"{url}/_stcore/health", timeout=1)
            return True
        except OSError:
            time.sleep(0.3)
    return False


def stop_server(server):
    """Stop Streamlit and its parallel workers."""
    try:
        parent = psutil.Process(server.pid)
        procs = parent.children(recursive=True) + [parent]
    except psutil.NoSuchProcess:
        return
    for p in procs:
        try:
            p.kill()
        except psutil.NoSuchProcess:
            pass


def main():
    port = free_port()
    url = f"http://127.0.0.1:{port}"
    with open(LOG, "w", encoding="utf-8") as log:
        server = start_server(port, log)
        try:
            webview.settings["ALLOW_DOWNLOADS"] = True   # off by default; the CSV / ZIP / PNG downloads need it
            window = webview.create_window("MotoRater Dashboard", html=PAGE.format("Starting MotoRater Dashboard..."),
                                           width=1500, height=950)
            closed = []
            window.events.closed += lambda: closed.append(True)

            def show_app():
                ready = wait_ready(server, url)
                if closed:
                    return
                if ready:
                    window.load_url(url)
                else:
                    window.load_html(PAGE.format(f"The dashboard could not start.<br>Details: {LOG}"))
            webview.start(show_app)   # returns when the window is closed
        finally:
            stop_server(server)


if __name__ == "__main__":
    main()
