import os
from pathlib import Path

APP_TITLE = "Loan Document Validation & Processing Tracker"
APP_ROOT = Path(__file__).resolve().parent.parent
UPLOAD_DIR = APP_ROOT / "uploads"
DB_PATH = Path(__file__).resolve().parent / "loan_tracker.db"

LITELLM_API_KEY = os.getenv("LITELLM_API_KEY", "sk-Tv5KWhn6rVDJ6y6y9VOdpg")
LITELLM_MODEL = os.getenv("LITELLM_MODEL", "openai/genailab-maas-gpt-5.4")
LITELLM_API_BASE = os.getenv("LITELLM_API_BASE", "https://genailab.tcs.in")

CORS_ORIGINS = ["*"]
API_PREFIX = "/api/v1"
MAX_UPLOAD_BYTES = 10 * 1024 * 1024
ALLOWED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".doc", ".docx"}