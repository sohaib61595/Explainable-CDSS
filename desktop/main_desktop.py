"""
Interpretable-CDSS Desktop Application Runner
Launches the integrated FastAPI backend and native desktop window via pywebview.
"""

import os
import sys
import time
import socket
import threading
from pathlib import Path

# Prevent uvicorn/logging AttributeError ('NoneType' has no 'isatty') when frozen with console=False
if sys.stdout is None:
    sys.stdout = open(os.devnull, "w", encoding="utf-8")
if sys.stderr is None:
    sys.stderr = open(os.devnull, "w", encoding="utf-8")

# Ensure paths are added
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
if getattr(sys, "frozen", False):
    BASE_DIR = getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
else:
    BASE_DIR = os.path.dirname(CURRENT_DIR)

if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

ML_DIR = os.path.join(BASE_DIR, "ml_pipeline")
if str(ML_DIR) not in sys.path:
    sys.path.insert(0, str(ML_DIR))

import traceback
import uvicorn


def _write_error_log(text: str) -> None:
    err_root = (
        os.path.dirname(os.path.abspath(sys.executable))
        if getattr(sys, "frozen", False)
        else str(BASE_DIR)
    )
    try:
        (Path(err_root) / "desktop_backend_error.log").write_text(text, encoding="utf-8")
    except OSError:
        pass


try:
    from ml_pipeline.server import app
except BaseException as exc:
    _write_error_log(f"Startup import failed: {type(exc).__name__}: {exc}\n{traceback.format_exc()}")
    raise


def is_port_in_use(port: int, host: str = "127.0.0.1") -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex((host, port)) == 0


def run_backend(port: int = 8000, errors: list | None = None):
    try:
        config = uvicorn.Config(
            app=app,
            host="127.0.0.1",
            port=port,
            log_level="error",
            access_log=False,
            log_config=None,
        )
        server = uvicorn.Server(config)
        server.run()
    except Exception as exc:
        if errors is not None:
            errors.append(f"{type(exc).__name__}: {exc}")


def main():
    port = 8000
    backend_errors: list[str] = []

    # Start backend server in a background daemon thread if not already running
    if not is_port_in_use(port):
        server_thread = threading.Thread(target=run_backend, args=(port, backend_errors), daemon=True)
        server_thread.start()

        # Wait up to 30 seconds for cold server/model initialization to bind
        for _ in range(300):
            if is_port_in_use(port) or not server_thread.is_alive():
                break
            time.sleep(0.1)

    if backend_errors:
        err_root = (
            os.path.dirname(os.path.abspath(sys.executable))
            if getattr(sys, "frozen", False)
            else str(BASE_DIR)
        )
        log_dest = Path(err_root) / "desktop_backend_error.log"
        try:
            log_dest.write_text("\n".join(backend_errors), encoding="utf-8")
        except OSError:
            pass

    # Launch desktop window with pywebview
    import webview

    target_url = f"http://127.0.0.1:{port}"
    webview.create_window(
        title="Interpretable-CDSS v2.5-RESEARCH | Decision Support System",
        url=target_url,
        width=1440,
        height=900,
        min_size=(1024, 700),
        text_select=True,
        confirm_close=False,
    )

    webview.start(private_mode=False)


if __name__ == "__main__":
    main()
