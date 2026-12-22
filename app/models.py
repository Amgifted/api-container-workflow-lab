"""Request/response schemas. Pydantic does the input validation."""

from __future__ import annotations

from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class CheckType(str, Enum):
    schema = "schema"
    completeness = "completeness"
    duplicates = "duplicates"
    ranges = "ranges"
    labelling = "labelling"
    other = "other"


class Status(str, Enum):
    pending = "pending"
    in_progress = "in_progress"
    passed = "passed"
    failed = "failed"


class Priority(str, Enum):
    low = "low"
    medium = "medium"
    high = "high"


class TaskCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: str = Field(min_length=3, max_length=120,
                       examples=["Check for duplicate image IDs"])
    dataset_name: str = Field(min_length=1, max_length=80,
                              examples=["synthetic-product-images-v1"])
    check_type: CheckType = CheckType.other
    status: Status = Status.pending
    priority: Priority = Priority.medium
    assignee: str | None = Field(default=None, max_length=80)
    notes: str | None = Field(default=None, max_length=1000)


class TaskUpdate(BaseModel):
    """Partial update: every field optional, unknown fields rejected."""

    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=3, max_length=120)
    dataset_name: str | None = Field(default=None, min_length=1, max_length=80)
    check_type: CheckType | None = None
    status: Status | None = None
    priority: Priority | None = None
    assignee: str | None = Field(default=None, max_length=80)
    notes: str | None = Field(default=None, max_length=1000)


class TaskOut(BaseModel):
    id: int
    title: str
    dataset_name: str
    check_type: CheckType
    status: Status
    priority: Priority
    assignee: str | None
    notes: str | None
    created_at: str
    updated_at: str


class TaskList(BaseModel):
    items: list[TaskOut]
    total: int
    limit: int
    offset: int


class HealthOut(BaseModel):
    status: str
    service: str
    version: str
