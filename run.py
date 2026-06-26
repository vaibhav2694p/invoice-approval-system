"""Launcher for backend and frontend."""
import sys, subprocess, os, threading


def backend():
    print("Backend at http://localhost:8000")
    subprocess.run([sys.executable, "-m", "uvicorn", "backend.main:app",
                    "--host", "0.0.0.0", "--port", "8000", "--reload"])


def frontend():
    print("Frontend at http://localhost:8501")
    env = os.environ.copy()
    env["BACKEND_BASE_URL"] = env.get("BACKEND_BASE_URL", "http://localhost:8000")
    subprocess.run([sys.executable, "-m", "streamlit", "run", "frontend/app.py",
                    "--server.port", "8501", "--server.address", "0.0.0.0"], env=env)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python run.py [backend|frontend|both]")
        sys.exit(1)
    cmd = sys.argv[1].lower()
    if cmd == "backend": backend()
    elif cmd == "frontend": frontend()
    elif cmd == "both":
        threading.Thread(target=backend, daemon=True).start()
        frontend()
    else:
        print("Unknown command.")
