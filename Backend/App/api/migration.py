from typing import Any
from uuid import UUID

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
    NoteCreate,
    ProjectCreate,
    TaskCreate,
)

router = APIRouter(prefix="/migration", tags=["Legacy data migration"])

RESOURCE_CONFIG: dict[str, tuple[type[Any], type[Any]]] = {
    "tasks": (Task, TaskCreate),
    "goals": (Goal, GoalCreate),
    "notes": (Note, NoteCreate),
    "projects": (Project, ProjectCreate),
}


@router.post("/{resource}", status_code=status.HTTP_200_OK)
def import_legacy_data(
    resource: str,
    payload: dict[str, Any],
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict[str, Any]:
    if resource not in RESOURCE_CONFIG:
        raise HTTPException(status_code=404, detail="Unsupported resource.")

    client_id = payload.get("client_id")
    records = payload.get("records")
    if not isinstance(client_id, str):
        raise HTTPException(status_code=422, detail="client_id must be a UUID.")
    try:
        client_id = str(UUID(client_id))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="client_id must be a UUID.") from exc

    if not isinstance(records, list) or len(records) > 1000:
        raise HTTPException(status_code=422, detail="records must be a list of at most 1000 items.")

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

    db.add_all(
        model(user_id=user.id, **record.model_dump())
        for record in validated_records
    )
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
