"""Start both the FastAPI backend and Vite React frontend with one command."""

import shutil
import signal
import socket
import subprocess
import sys
import time
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent
FRONTEND_DIR = PROJECT_ROOT / "frontend"


def resolve_python() -> str:
    candidates = [
        *(PROJECT_ROOT / folder / "Scripts" / "python.exe" for folder in ("venv", ".venv", "env")),
        *(PROJECT_ROOT.parent / folder / "Scripts" / "python.exe" for folder in ("venv", ".venv", "env")),
        Path(sys.executable),
    ]
    for candidate in candidates:
        if not candidate.exists():
            continue
        check = subprocess.run(
            [str(candidate), "-c", "import uvicorn, fastapi"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        if check.returncode == 0:
            return str(candidate)
    return sys.executable


def resolve_npm() -> str:
    npm_exe = shutil.which("npm.cmd") or shutil.which("npm")
    if not npm_exe:
        raise FileNotFoundError(
            "npm was not found on PATH. Install Node.js and ensure npm is on PATH."
        )
    return npm_exe


def wait_for_backend(proc: subprocess.Popen, host: str = "127.0.0.1", port: int = 8000, timeout: float = 120.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            return False
        try:
            with socket.create_connection((host, port), timeout=1.0):
                return True
        except OSError:
            time.sleep(0.5)
    return proc.poll() is None


def stop_process(proc: subprocess.Popen | None) -> None:
    if proc is None or proc.poll() is not None:
        return
    proc.terminate()
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proc.kill()


def main() -> int:
    python_exe = resolve_python()
    npm_exe = resolve_npm()

    backend_cmd = [
        python_exe,
        "-m",
        "uvicorn",
        "app.main:app",
        "--host",
        "127.0.0.1",
        "--port",
        "8000",
    ]
    if "--reload" in sys.argv[1:]:
        backend_cmd.append("--reload")
    frontend_cmd = [npm_exe, "run", "dev", "--", "--bypass-lock"]

    print(f"Using Python: {python_exe}")
    print("Starting PlantID backend (http://127.0.0.1:8000)...")
    backend_proc = subprocess.Popen(backend_cmd, cwd=str(PROJECT_ROOT))

    print("Waiting for FastAPI & TensorFlow model to finish loading...")
    if not wait_for_backend(backend_proc):
        print("Backend failed to start. Check the FastAPI error output above.")
        stop_process(backend_proc)
        return backend_proc.returncode or 1

    print("Backend is ready! Starting PlantID frontend (http://localhost:5173)...")
    frontend_proc = subprocess.Popen(frontend_cmd, cwd=str(FRONTEND_DIR))

    def handle_signal(_signum, _frame):
        raise KeyboardInterrupt

    signal.signal(signal.SIGINT, handle_signal)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, handle_signal)

    try:
        while True:
            backend_rc = backend_proc.poll()
            frontend_rc = frontend_proc.poll()

            if backend_rc is not None:
                print(f"Backend exited with code {backend_rc}. Stopping frontend...")
                stop_process(frontend_proc)
                return backend_rc

            if frontend_rc is not None:
                print(f"Frontend exited with code {frontend_rc}. Stopping backend...")
                stop_process(backend_proc)
                return frontend_rc

            time.sleep(0.5)
    except KeyboardInterrupt:
        print("\nShutting down PlantID backend and frontend...")
        stop_process(frontend_proc)
        stop_process(backend_proc)
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
