#!/usr/bin/env python3
"""
Startup script for the Interview Preparation Platform.
Launches both FastAPI backend and Streamlit frontend.

Usage:
    python start.py
"""
import subprocess
import sys
import os
import time
import threading

ROOT = os.path.dirname(os.path.abspath(__file__))


def print_banner():
    print("""
╔══════════════════════════════════════════════════════════╗
║        🎯 Interview Preparation Platform                 ║
║        AI-Powered Personalized Interview Coach           ║
╠══════════════════════════════════════════════════════════╣
║  FastAPI Backend  → http://localhost:8000                ║
║  API Docs         → http://localhost:8000/docs           ║
║  Streamlit UI     → http://localhost:8501                ║
╚══════════════════════════════════════════════════════════╝
""")


def run_backend():
    print("🚀 Starting FastAPI backend on port 8000...")
    subprocess.run(
        [sys.executable, "-m", "uvicorn", "backend.main:app",
         "--host", "0.0.0.0", "--port", "8000", "--reload"],
        cwd=ROOT,
    )


def run_frontend():
    time.sleep(3)  # Wait for backend to start
    print("🎨 Starting Streamlit frontend on port 8501...")
    subprocess.run(
        [sys.executable, "-m", "streamlit", "run", "frontend/app.py",
         "--server.port", "8501",
         "--server.headless", "true",
         "--browser.gatherUsageStats", "false"],
        cwd=ROOT,
    )


if __name__ == "__main__":
    print_banner()

    # Check .env
    if not os.path.exists(os.path.join(ROOT, ".env")):
        print("⚠️  No .env file found! Copying from .env.example...")
        if os.path.exists(os.path.join(ROOT, ".env.example")):
            import shutil
            shutil.copy(os.path.join(ROOT, ".env.example"), os.path.join(ROOT, ".env"))
            print("✅ .env created. Please update it with your API keys and DB credentials before continuing.\n")
        else:
            print("❌ No .env.example found either. Please create a .env file.")
        sys.exit(1)

    backend_thread = threading.Thread(target=run_backend, daemon=True)
    frontend_thread = threading.Thread(target=run_frontend, daemon=True)

    backend_thread.start()
    frontend_thread.start()

    try:
        backend_thread.join()
        frontend_thread.join()
    except KeyboardInterrupt:
        print("\n👋 Shutting down Interview Prep Platform...")
