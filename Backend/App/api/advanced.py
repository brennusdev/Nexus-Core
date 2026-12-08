import json
import os
import shlex
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile, File, status
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.orm import Session

import App.core.config as config
from App.api.auth import get_current_user
from App.core.database import engine, get_db
from App.models.advanced import AnalyticsEvent, AuditEvent, SyncState
from App.models.goal import Goal
from App.models.note import Note
from App.models.project import Project
from App.models.task import Task
from App.models.user import User
from App.services import storage_service


router = APIRouter(tags=["Advanced"])


class AnalyticsCreate(BaseModel):
    event_type: str = Field(min_length=1, max_length=100)
    properties: dict = Field(default_factory=dict)


class SyncCreate(BaseModel):
    device_id: str = Field(min_length=1, max_length=100)
    resource: str = Field(min_length=1, max_length=100)
    payload: dict
    base_revision: int | None = Field(default=None, ge=1)


class SQLQuery(BaseModel):
    sql: str = Field(min_length=1, max_length=4000)


class TerminalCommand(BaseModel):
    command: str = Field(min_length=1, max_length=1000)


class FileWrite(BaseModel):
    path: str = Field(min_length=1, max_length=500)
    content: str = Field(max_length=2_000_000)


class FileDelete(BaseModel):
    path: str = Field(min_length=1, max_length=500)


class BackupRestore(BaseModel):
    version: int
    tasks: list[dict] = Field(default_factory=list)
    goals: list[dict] = Field(default_factory=list)
    notes: list[dict] = Field(default_factory=list)
    projects: list[dict] = Field(default_factory=list)


def sandbox_root() -> Path:
    root = Path(config.FILE_SANDBOX_ROOT).resolve() if config.FILE_SANDBOX_ROOT else (
        Path(__file__).resolve().parents[2] / "sandbox"
    )
    root.mkdir(parents=True, exist_ok=True)
    return root


def safe_file_path(relative: str) -> Path:
    root = sandbox_root()
    candidate = (root / relative).resolve()
    if candidate == root or root not in candidate.parents:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Caminho fora da area permitida.")
    return candidate


def audit(db: Session, user: User, request: Request, action: str, resource: str | None = None, details: str | None = None):
    db.add(AuditEvent(
        user_id=user.id,
        action=action,
        resource=resource,
        ip_address=request.client.host if request.client else None,
        details=details,
    ))
    db.commit()


@router.post("/analytics/events")
def track_analytics(payload: AnalyticsCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> dict:
    item = AnalyticsEvent(user_id=user.id, event_type=payload.event_type, properties=json.dumps(payload.properties))
    db.add(item)
    db.commit()
    db.refresh(item)
    return {"id": item.id, "event_type": item.event_type, "properties": payload.properties}


@router.get("/analytics/summary")
def analytics_summary(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> dict:
    rows = db.query(AnalyticsEvent).filter(AnalyticsEvent.user_id == user.id).all()
    counts: dict[str, int] = {}
    for row in rows:
        counts[row.event_type] = counts.get(row.event_type, 0) + 1
    return {"event_count": len(rows), "events": counts}


@router.post("/files/upload")
async def upload_file(
    request: Request,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    content = await file.read()
    if len(content) > 10_000_000:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="Arquivo excede 10 MB.")
    try:
        result = storage_service.save_upload(file.filename or "arquivo", content)
    except RuntimeError as exc:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
    audit(db, user, request, "files.upload", "files", json.dumps(result))
    return result


@router.post("/sync")
def sync_resource(payload: SyncCreate, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> dict:
    existing = db.query(SyncState).filter(
        SyncState.user_id == user.id,
        SyncState.device_id == payload.device_id,
        SyncState.resource == payload.resource,
    ).first()
    if existing:
        if payload.base_revision is not None and payload.base_revision != existing.revision:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "message": "Dados modificados em outro dispositivo.",
                    "server_revision": existing.revision,
                    "server_payload": json.loads(existing.payload),
                },
            )
        existing.revision += 1
        existing.payload = json.dumps(payload.payload)
        existing.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
        db.commit()
        db.refresh(existing)
        return {"revision": existing.revision, "device_id": existing.device_id, "resource": existing.resource}
    state = SyncState(
        user_id=user.id,
        device_id=payload.device_id,
        resource=payload.resource,
        revision=1,
        payload=json.dumps(payload.payload),
    )
    db.add(state)
    db.commit()
    db.refresh(state)
    return {"revision": state.revision, "device_id": state.device_id, "resource": state.resource}


@router.get("/sync/{resource}")
def get_sync_resource(resource: str, device_id: str, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> dict:
    state = db.query(SyncState).filter(
        SyncState.user_id == user.id,
        SyncState.device_id == device_id,
        SyncState.resource == resource,
    ).first()
    if not state:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Estado de sincronizacao nao encontrado.")
    return {"revision": state.revision, "device_id": state.device_id, "resource": state.resource, "payload": json.loads(state.payload)}


@router.get("/audit")
def list_audit(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> list[dict]:
    rows = db.query(AuditEvent).filter(AuditEvent.user_id == user.id).order_by(AuditEvent.created_at.desc()).limit(500).all()
    return [{"id": row.id, "action": row.action, "resource": row.resource, "ip_address": row.ip_address, "details": row.details, "created_at": row.created_at} for row in rows]


@router.post("/database/query")
def database_query(payload: SQLQuery, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> dict:
    sql = payload.sql.strip()
    normalized = " ".join(sql.lower().split())
    forbidden = (
        "insert ", "update ", "delete ", "drop ", "alter ", "create ",
        "truncate ", "grant ", "revoke ", "select into ",
    )
    if not normalized.startswith("select ") and not normalized.startswith("with "):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Somente consultas SELECT/WITH sao permitidas.")
    if any(word in f" {normalized} " for word in forbidden):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="A consulta contem operacoes nao permitidas.")
    try:
        with engine.connect() as connection:
            result = connection.execute(text(sql))
            rows = [dict(row._mapping) for row in result.fetchmany(100)]
            audit(db, user, request, "database.query", "database", sql[:500])
            return {"columns": list(rows[0].keys()) if rows else [], "rows": rows}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Consulta invalida.") from exc


@router.post("/terminal/execute")
def execute_terminal(payload: TerminalCommand, request: Request, db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> dict:
    parts = shlex.split(payload.command, posix=False)
    executable = parts[0].lower()
    allowed = {
        "git": {"status", "log", "branch", "rev-parse"},
        "python": {"--version"},
        "node": {"--version"},
        "npm": {"--version"},
    }
    if executable not in allowed:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Comando nao permitido.")
    if len(parts) < 2 or parts[1].lower() not in allowed[executable]:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Subcomando nao permitido.")
    try:
        result = subprocess.run(parts, cwd=str(sandbox_root()), capture_output=True, text=True, timeout=10, shell=False)
        audit(db, user, request, "terminal.execute", "terminal", payload.command)
        return {"exit_code": result.returncode, "stdout": result.stdout[-10000:], "stderr": result.stderr[-10000:]}
    except subprocess.TimeoutExpired as exc:
        raise HTTPException(status_code=status.HTTP_504_GATEWAY_TIMEOUT, detail="Comando excedeu o limite de 10 segundos.") from exc


@router.get("/files")
def list_files(path: str = "", user: User = Depends(get_current_user)) -> list[dict]:
    folder = safe_file_path(path)
    if not folder.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Diretorio nao encontrado.")
    if not folder.is_dir():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Caminho nao e um diretorio.")
    return [{"name": item.name, "path": str(item.relative_to(sandbox_root())).replace("\\", "/"), "directory": item.is_dir(), "size": item.stat().st_size} for item in folder.iterdir()]


@router.post("/files/read")
def read_file(payload: FileDelete, user: User = Depends(get_current_user)) -> dict:
    path = safe_file_path(payload.path)
    if not path.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Arquivo nao encontrado.")
    if path.stat().st_size > 2_000_000:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="Arquivo excede 2 MB.")
    return {"path": payload.path, "content": path.read_text(encoding="utf-8", errors="replace")}


@router.put("/files/write")
def write_file(payload: FileWrite, user: User = Depends(get_current_user)) -> dict:
    path = safe_file_path(payload.path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(payload.content, encoding="utf-8")
    return {"path": payload.path, "size": path.stat().st_size}


@router.delete("/files")
def delete_file(payload: FileDelete, user: User = Depends(get_current_user)) -> dict:
    path = safe_file_path(payload.path)
    if not path.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Arquivo nao encontrado.")
    path.unlink()
    return {"deleted": True}


@router.get("/backup/export")
def backup_export(db: Session = Depends(get_db), user: User = Depends(get_current_user)) -> dict:
    def dump(model):
        rows = db.query(model).filter(model.user_id == user.id).all()
        return [{column.name: getattr(row, column.name) for column in model.__table__.columns if column.name != "password"} for row in rows]
    return {
        "version": 1,
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "tasks": dump(Task),
        "goals": dump(Goal),
        "notes": dump(Note),
        "projects": dump(Project),
    }


@router.post("/backup/restore")
def backup_restore(
    payload: BackupRestore,
    request: Request,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict:
    if payload.version != 1:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Versao de backup nao suportada.")
    counts = {"tasks": 0, "goals": 0, "notes": 0, "projects": 0}
    for model, values, key in (
        (Task, payload.tasks, "tasks"),
        (Goal, payload.goals, "goals"),
        (Note, payload.notes, "notes"),
        (Project, payload.projects, "projects"),
    ):
        for record in values:
            data = dict(record)
            data.pop("id", None)
            data.pop("user_id", None)
            data.pop("created_at", None)
            data.pop("updated_at", None)
            for key in ("labels", "depends_on", "shared_with"):
                if key in data and isinstance(data[key], (list, dict)):
                    data[key] = json.dumps(data[key])
            db.add(model(user_id=user.id, **data))
            counts[key] += 1
    db.commit()
    audit(db, user, request, "backup.restore", "backup", json.dumps(counts))
    return counts
