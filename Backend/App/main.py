import asyncio
import json
import logging
import time
import uuid
from datetime import datetime, timezone

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from sqlalchemy.exc import SQLAlchemyError

from App.core.config import ALGORITHM, CORS_ORIGINS, ENVIRONMENT, REDIS_URL
import App.core.config as app_config

# CORRECAO: Importa os models no startup da aplicacao.
# MOTIVO: Sem isso o SQLAlchemy nao registra as tabelas (Base.metadata)
#         e o Alembic nao encontra os models para gerar migracoes.
import App.models.user  # noqa: F401
import App.models.task  # noqa: F401
import App.models.goal  # noqa: F401
import App.models.note  # noqa: F401
import App.models.project  # noqa: F401
import App.models.legacy_import  # noqa: F401
import App.models.session  # noqa: F401
import App.models.recovery_code  # noqa: F401
import App.models.password_history  # noqa: F401
import App.models.profile_history  # noqa: F401
import App.models.advanced  # noqa: F401
from App.api.auth import router as auth_router
from App.api.crud import create_crud_router
from App.api.migration import router as migration_router
from App.api.integrations import router as integrations_router
from App.api.advanced import router as advanced_router
from App.models.task import Task
from App.models.goal import Goal
from App.models.note import Note
from App.models.project import Project
from App.schemas.resources import (
    TaskCreate, TaskUpdate, TaskOut, GoalCreate, GoalUpdate, GoalOut,
    NoteCreate, NoteUpdate, NoteOut, ProjectCreate, ProjectUpdate, ProjectOut,
)
from App.services.monitoring import prometheus_metrics, record_request, send_server_error_alert
from App.services.redis_service import is_redis_available

logger = logging.getLogger("nexus.api")
logger.setLevel(logging.INFO)

if app_config.SENTRY_DSN:
    try:
        import sentry_sdk
        sentry_sdk.init(
            dsn=app_config.SENTRY_DSN,
            environment=ENVIRONMENT,
            traces_sample_rate=0.1,
        )
    except ImportError:
        logger.warning("Sentry SDK não instalado; monitoramento de erros desativado.")


def _log_event(event: str, **fields: object) -> None:
    logger.info(json.dumps({"event": event, **fields}, ensure_ascii=False))


app = FastAPI(
    title="Nexus Core API",
    description="Backend oficial do Nexus Core",
    version="1.1.0",
)
app.add_middleware(GZipMiddleware, minimum_size=1024)

# ============================================================
# CORS - OBRIGATORIO para o frontend chamar a API no navegador
# ============================================================
# MOTIVO: Sem CORS o browser bloqueia fetch de http://localhost:5500
#         (Live Server) ou :8000 para http://localhost:8000 (API).
# FRONTALIZADO: CORS_ORIGINS no .env (lista separada por virgula),
#         com fallback para os portes de dev mais comuns.
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.middleware("http")
async def request_logging_middleware(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex
    started = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        duration = time.perf_counter() - started
        route = request.scope.get("route")
        path = getattr(route, "path", request.url.path)
        if record_request(request.method, path, 500, duration):
            asyncio.create_task(asyncio.to_thread(send_server_error_alert))
        _log_event(
            "request_failed",
            method=request.method,
            path=request.url.path,
            request_id=request_id,
        )
        raise

    duration = time.perf_counter() - started
    duration_ms = round(duration * 1000, 2)
    route = request.scope.get("route")
    path = getattr(route, "path", request.url.path)
    if record_request(request.method, path, response.status_code, duration):
        asyncio.create_task(asyncio.to_thread(send_server_error_alert))
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    _log_event(
        "request_completed",
        method=request.method,
        path=request.url.path,
        status=response.status_code,
        duration_ms=duration_ms,
        request_id=request_id,
    )
    return response


@app.get("/metrics", include_in_schema=False)
def metrics() -> Response:
    return Response(
        content=prometheus_metrics(),
        media_type="text/plain; version=0.0.4; charset=utf-8",
    )


# ============================================================
# Routers
# ============================================================
app.include_router(auth_router)
app.include_router(migration_router)
app.include_router(integrations_router)
app.include_router(advanced_router)
app.include_router(create_crud_router(Task, TaskCreate, TaskUpdate, TaskOut, "/tasks", "Tasks"))
app.include_router(create_crud_router(Goal, GoalCreate, GoalUpdate, GoalOut, "/goals", "Goals"))
app.include_router(create_crud_router(Note, NoteCreate, NoteUpdate, NoteOut, "/notes", "Notes"))
app.include_router(create_crud_router(Project, ProjectCreate, ProjectUpdate, ProjectOut, "/projects", "Projects"))


@app.get("/")
def root():
    return {
        "project": "Nexus Core",
        "version": app.version,
        "status": "running",
    }


@app.get("/version", summary="Retorna a versao e o ambiente da API")
def version():
    return {
        "project": app.title,
        "version": app.version,
        "environment": ENVIRONMENT,
        "algorithm": ALGORITHM,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/health")
def health(response: Response):
    # CORRECAO: health check agora testa o banco de verdade.
    from sqlalchemy import text
    from App.core.database import engine
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        db = "up"
    except SQLAlchemyError:
        db = "down"

    redis_status = "not_configured"
    if REDIS_URL:
        redis_status = "up" if is_redis_available(REDIS_URL) else "down"

    healthy = db == "up" and redis_status != "down"
    response.status_code = 200 if healthy else 503
    return {
        "status": "healthy" if healthy else "degraded",
        "database": db,
        "redis": redis_status,
    }