"""FastAPI entry point. Run with:  uvicorn app.main:app --reload
(from inside the backend/ folder)
"""
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .config import get_settings
from .db import get_supabase
from .errors import AppError
from .routers import chat, core, documents, onboarding

app = FastAPI(title="SocietyDesk API", version="1.0.0")

# CORS: browsers block a page on localhost:3000 from calling localhost:8000
# unless the API says that origin is allowed. We allow only our own frontend(s).
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(AppError)
def app_error_handler(_: Request, exc: AppError):
    """Turn our service errors (PermissionDenied, NotFound...) into HTTP responses."""
    return JSONResponse(status_code=exc.status_code, content={"detail": str(exc)})


app.include_router(onboarding.router)
app.include_router(core.router)
app.include_router(documents.router)
app.include_router(chat.router)


@app.get("/health")
def health():
    """Liveness check: is the API process up? (Render/Railway ping this.)"""
    return {"status": "ok"}


@app.get("/health/db")
def health_db():
    """Is the database reachable and are the migrations applied?"""
    try:
        get_supabase().table("buildings").select("id").limit(1).execute()
        return {"status": "ok", "database": "connected"}
    except Exception as exc:  # report the problem instead of a bare 500
        return {"status": "error", "database": str(exc)}
