import json
from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ResourceBase(BaseModel):
    model_config = ConfigDict(extra="forbid")


class TaskCreate(ResourceBase):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = None
    completed: bool = False
    priority: str = Field(default="normal", pattern="^(low|normal|high|urgent)$")
    labels: list[str] = Field(default_factory=list, max_length=50)
    due_at: datetime | None = None
    depends_on: list[int] = Field(default_factory=list, max_length=500)
    pomodoro_seconds: int = Field(default=0, ge=0)


class TaskUpdate(ResourceBase):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    completed: bool | None = None
    priority: str | None = Field(default=None, pattern="^(low|normal|high|urgent)$")
    labels: list[str] | None = None
    due_at: datetime | None = None
    depends_on: list[int] | None = None
    pomodoro_seconds: int | None = Field(default=None, ge=0)


class TaskOut(TaskCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int
    created_at: datetime
    updated_at: datetime

    @field_validator("labels", "depends_on", mode="before")
    @classmethod
    def decode_json_lists(cls, value):
        if not isinstance(value, str):
            return value
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return [] if value else []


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
    shared_with: list[str] = Field(default_factory=list, max_length=100)


class ProjectUpdate(ResourceBase):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None
    shared_with: list[str] | None = None


class ProjectOut(ProjectCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    user_id: int
    created_at: datetime
    updated_at: datetime

    @field_validator("shared_with", mode="before")
    @classmethod
    def decode_shared_with(cls, value):
        if not isinstance(value, str):
            return value
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return []


class LegacyImportRequest(ResourceBase):
    client_id: UUID
    records: list[dict[str, Any]] = Field(max_length=1000)
