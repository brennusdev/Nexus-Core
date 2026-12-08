import json
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from App.api.auth import get_current_user
from App.core.database import get_db
from App.models.goal import Goal
from App.models.legacy_import import LegacyImport
from App.models.note import Note
from App.models.project import Project
from App.models.task import Task
from App.models.user import User
from App.schemas.resources import (
    GoalCreate,
    LegacyImportRequest,
    NoteCreate,
    ProjectCreate,
    TaskCreate,
)

router = APIRouter(prefix="/migration", tags=["Legacy data migration"])
MAX_IMPORT_BYTES = 2 * 1024 * 1024

RESOURCE_CONFIG: dict[str, tuple[type[Any], type[Any]]] = {
    "tasks": (Task, TaskCreate),
    "goals": (Goal, GoalCreate),
    "notes": (Note, NoteCreate),
    "projects": (Project, ProjectCreate),
}


@router.post("/{resource}", status_code=status.HTTP_200_OK)
def import_legacy_data(
    resource: str,
    payload: LegacyImportRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict[str, Any]:
    if resource not in RESOURCE_CONFIG:
        raise HTTPException(status_code=404, detail="Unsupported resource.")

    payload_size = len(
        json.dumps(payload.model_dump(mode="json"), ensure_ascii=False).encode("utf-8")
    )
    if payload_size > MAX_IMPORT_BYTES:
        raise HTTPException(status_code=413, detail="Import payload exceeds the 2 MiB limit.")

    client_id = str(payload.client_id)
    records = payload.records

    existing = (
        db.query(LegacyImport)
        .filter_by(user_id=user.id, client_id=client_id, resource=resource)
        .first()
    )
    if existing:
        return {"imported": False, "count": 0}

    model, create_schema = RESOURCE_CONFIG[resource]
    try:
        validated_records = [create_schema.model_validate(record) for record in records]
    except ValidationError as exc:
        raise HTTPException(status_code=422, detail=exc.errors()) from exc

    serialized_records = []
    for record in validated_records:
        data = record.model_dump()
        for key in ("labels", "depends_on", "shared_with"):
            if key in data and isinstance(data[key], (list, dict)):
                data[key] = json.dumps(data[key])
        serialized_records.append(model(user_id=user.id, **data))
    db.add_all(serialized_records)
    db.add(
        LegacyImport(
            user_id=user.id,
            client_id=client_id,
            resource=resource,
        )
    )
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if (
            db.query(LegacyImport)
            .filter_by(user_id=user.id, client_id=client_id, resource=resource)
            .first()
        ):
            return {"imported": False, "count": 0}
        raise exc

    return {"imported": True, "count": len(validated_records)}
