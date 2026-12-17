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


APP_ID = "MotoRater.Dashboard"   # must match AppUserModelID of the installer's shortcuts


def set_app_id():
    """Own taskbar group, so Windows shows our icon instead of pythonw's."""
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)


def set_window_icon(title):
    """pywebview ignores icon= on Windows: set motorater.ico on the window with the Win32 API."""
    ico = APP_DIR / "motorater.ico"
    if sys.platform != "win32" or not ico.exists():
        return
    import ctypes
    from ctypes import wintypes
    user32 = ctypes.windll.user32
    user32.FindWindowW.restype = wintypes.HWND
    user32.LoadImageW.restype = wintypes.HANDLE
    user32.LoadImageW.argtypes = [wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT, ctypes.c_int, ctypes.c_int, wintypes.UINT]
    user32.SendMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    for _ in range(50):   # the window may not exist yet when webview.start calls us
        hwnd = user32.FindWindowW(None, title)
        if hwnd:
            break
        time.sleep(0.1)
    else:
        return
    for which, size in ((1, 256), (0, 16)):   # ICON_BIG (taskbar, Alt+Tab), ICON_SMALL (title bar)
        h = user32.LoadImageW(None, str(ico), 1, size, size, 0x10)   # IMAGE_ICON, LR_LOADFROMFILE
        if h:
            user32.SendMessageW(hwnd, 0x80, which, h)   # WM_SETICON


def main():
    set_app_id()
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
                set_window_icon(window.title)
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
