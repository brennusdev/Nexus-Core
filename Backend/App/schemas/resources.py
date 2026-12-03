from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ResourceBase(BaseModel):
    model_config = ConfigDict(extra="forbid")


class TaskCreate(ResourceBase):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = None
    completed: bool = False


class TaskUpdate(ResourceBase):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    completed: bool | None = None


class TaskOut(TaskCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int
    created_at: datetime
    updated_at: datetime


class GoalCreate(ResourceBase):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = None
    completed: bool = False


class GoalUpdate(ResourceBase):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    completed: bool | None = None


class GoalOut(GoalCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int
    created_at: datetime
    updated_at: datetime


class NoteCreate(ResourceBase):
    title: str = Field(min_length=1, max_length=200)
    content: str


class NoteUpdate(ResourceBase):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    content: str | None = None


class NoteOut(NoteCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int
    created_at: datetime
    updated_at: datetime


class ProjectCreate(ResourceBase):
    name: str = Field(min_length=1, max_length=200)
    description: str | None = None


class ProjectUpdate(ResourceBase):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None


class ProjectOut(ProjectCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int
    created_at: datetime
    updated_at: datetime


class LegacyImportRequest(ResourceBase):
    client_id: UUID
    records: list[dict[str, Any]] = Field(max_length=1000)
