"""Shared Pydantic v2 base schemas and common mixins."""

from datetime import datetime
import uuid

from pydantic import BaseModel, ConfigDict


class ORMBaseSchema(BaseModel):
    """Base schema configured for SQLAlchemy ORM attribute loading."""

    model_config = ConfigDict(from_attributes=True)


class TimestampedSchema(ORMBaseSchema):
    """Read schema mixin with UUID id and audit timestamps."""

    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
