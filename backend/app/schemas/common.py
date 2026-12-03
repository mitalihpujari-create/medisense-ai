"""Shared Pydantic base classes and common response models."""

from pydantic import BaseModel, ConfigDict


class BaseSchema(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        str_strip_whitespace=True,
    )


class MessageResponse(BaseSchema):
    message: str