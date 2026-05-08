"""FastAPI application entrypoint."""

import logging
import time
import traceback

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from app.api.v1 import api_router
from app.core.config import settings
from app.core.database import Base, SessionLocal, engine
from app.core.limiter import limiter
from app.core.logging import (
    configure_logging,
    gen_request_id,
    log_event,
    request_id_ctx,
)
from app.models.logs import ApiTimingLog, ErrorLog


configure_logging("INFO")
logger = logging.getLogger("app")


# For SQLite/local dev we auto-create tables. In Docker/Postgres, alembic owns migrations.
def _ensure_schema_for_local() -> None:
    if settings.DATABASE_URL.startswith("sqlite"):
        Base.metadata.create_all(bind=engine)


_ensure_schema_for_local()


app = FastAPI(
    title=settings.APP_NAME,
    version="0.1.0",
    description="Vocaloid AI MV generator backend - FastAPI + Celery + FFmpeg",
)

# Rate limiting (slowapi) — in-memory by default. For multi-worker deployments
# you can swap the limiter's storage_uri to redis:// (see slowapi docs).
app.state.limiter = limiter
app.add_middleware(SlowAPIMiddleware)


@app.exception_handler(RateLimitExceeded)
async def _rate_limit_handler(request: Request, exc: RateLimitExceeded) -> JSONResponse:
    return JSONResponse(
        status_code=429,
        content={"detail": f"Too many requests. Limit: {exc.detail}"},
    )


app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS or ["*"],
    # Permit Vercel preview deploys (frontend-foo-bar.vercel.app) when enabled.
    allow_origin_regex=(
        r"https://.*\.vercel\.app$" if settings.ALLOW_VERCEL_PREVIEWS else None
    ),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def request_id_and_timing(request: Request, call_next):
    """Inject request-id, time the call, and persist timing/error logs."""
    rid = request.headers.get("x-request-id") or gen_request_id()
    token = request_id_ctx.set(rid)

    start = time.perf_counter()
    status_code = 500
    try:
        response = await call_next(request)
        status_code = response.status_code
        return response
    except Exception as exc:  # noqa: BLE001
        # Persist error log so admin panel sees it
        with SessionLocal() as db:
            db.add(
                ErrorLog(
                    request_id=rid,
                    level="ERROR",
                    source=f"api:{request.method} {request.url.path}",
                    message=str(exc) or exc.__class__.__name__,
                    stack=traceback.format_exc(),
                    context={"path": request.url.path, "method": request.method},
                )
            )
            db.commit()
        log_event("unhandled_error", path=request.url.path, error=str(exc))
        return JSONResponse(status_code=500, content={"detail": "Internal server error", "request_id": rid})
    finally:
        elapsed_ms = int((time.perf_counter() - start) * 1000)
        # Persist timing for slow-api dashboard. Skip OPTIONS to keep noise down.
        if request.method != "OPTIONS":
            try:
                with SessionLocal() as db:
                    db.add(
                        ApiTimingLog(
                            request_id=rid,
                            method=request.method,
                            path=request.url.path,
                            status_code=status_code,
                            duration_ms=elapsed_ms,
                        )
                    )
                    db.commit()
            except Exception:  # noqa: BLE001
                logger.exception("failed to persist timing log")
        log_event(
            "http",
            method=request.method,
            path=request.url.path,
            status=status_code,
            ms=elapsed_ms,
            request_id=rid,
        )
        request_id_ctx.reset(token)


app.include_router(api_router, prefix="/api")


@app.get("/", tags=["health"])
def root() -> dict:
    return {"name": settings.APP_NAME, "version": "0.1.0", "env": settings.ENV}


@app.get("/healthz", tags=["health"])
def healthz() -> dict:
    return {"status": "ok"}
