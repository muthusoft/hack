"""Run: python -m uvicorn main:app --host 127.0.0.1 --port 8000"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from backend.main import app  # noqa: E402, F401