import os
from pathlib import Path

from fastapi import FastAPI

# Fix broken corporate SSL_CERT_FILE before any httpx/litellm usage
for _ssl_key in ("SSL_CERT_FILE", "REQUESTS_CA_BUNDLE", "CURL_CA_BUNDLE"):
    _ssl_path = os.environ.get(_ssl_key)
    if _ssl_path and not Path(_ssl_path).is_file():
        os.environ.pop(_ssl_key, None)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse

from backend.config import APP_TITLE, CORS_ORIGINS
from backend.database import SessionLocal, init_db
from backend.routers import ai_routes, applications, documents, reference, reports
from backend.services.seed import seed_reference_data

app = FastAPI(title=APP_TITLE, version="2.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_FRONTEND = Path(__file__).resolve().parent.parent / "frontend" / "index.html"

app.include_router(reference.router)
app.include_router(applications.router)
app.include_router(documents.router)
app.include_router(ai_routes.router)
app.include_router(reports.router)


@app.on_event("startup")
def on_startup() -> None:
    init_db()
    db = SessionLocal()
    try:
        seed_reference_data(db)
    finally:
        db.close()


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "app": APP_TITLE, "api": "/api/v1", "ready": True}


@app.get("/", response_class=HTMLResponse)
def serve_frontend() -> HTMLResponse:
    if not _FRONTEND.exists():
        return HTMLResponse("<h1>Frontend missing</h1>", status_code=200)
    return HTMLResponse(_FRONTEND.read_text(encoding="utf-8"))