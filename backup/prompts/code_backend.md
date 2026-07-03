Generate a COMPLETE, runnable `backend/main.py` FastAPI application for this exact business problem.

Business Problem: {{BUSINESS_PROBLEM}}

Project: {{PROJECT_NAME}} — {{TAGLINE}}

Implement every endpoint in the API spec using the models and schemas already defined.

---
## Prior Pipeline Artifacts (implement exactly — do not contradict)
{{PRIOR_ARTIFACTS}}
---

CRITICAL — follow exactly:
- File: `backend/main.py` only
- Import LLM settings from `backend.config` (`LITELLM_API_KEY`, `LITELLM_MODEL`, `LITELLM_API_BASE`) — do NOT hardcode API keys
- Import `get_db`, `init_db` from `backend.database`
- Import ORM models from `backend.models`
- Import Pydantic schemas from `backend.schemas`
- NEVER define SQLAlchemy ORM in this file (no `mapped_column`, `__tablename__`, `DeclarativeBase`)
- Create `app = FastAPI(title=..., version="1.0.0")` using `APP_TITLE` from config
- Add CORS middleware using `CORS_ORIGINS` from config
- Call `init_db()` on startup (`@app.on_event("startup")` or lifespan)
- Implement ALL REST endpoints from the API spec (paths and methods must match)
- If requirements mention AI, add `POST /api/ai/analyze` using LiteLLM from config (with try/except stub fallback)
- Add `GET /health` returning `{"status": "ok", "app": APP_TITLE}`
- Serve frontend at `GET /` by reading `../frontend/index.html` with `HTMLResponse`
- Use proper HTTPException error handling and DB session rollback on errors
- NEVER truncate — must compile and include every endpoint through the final line
- Output ONLY the complete backend/main.py. No markdown fences. No explanations.