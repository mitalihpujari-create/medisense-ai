"""SQLAlchemy declarative base, PostgreSQL naming conventions, and shared mixins."""

from datetime import datetime, timezone
from enum import Enum as PyEnum
import uuid

from sqlalchemy import DateTime, MetaData, func
from sqlalchemy.dialects.postgresql import ENUM as PGEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


def pg_enum(
    enum_cls: type[PyEnum],
    name: str,
    *,
    create_type: bool = True,
) -> PGEnum:
    """Create a PostgreSQL Enum bound to Python Enum value strings."""
    return PGEnum(
        enum_cls,
        name=name,
        values_callable=lambda cls: [member.value for member in cls],
        create_type=create_type,
        validate_strings=True,
    )


POSTGRES_NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_N_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

# Compatibility alias for existing backend code.
NAMING_CONVENTION = POSTGRES_NAMING_CONVENTION


class Base(DeclarativeBase):
    """Shared SQLAlchemy declarative base for all MediSense AI models."""

    metadata = MetaData(naming_convention=POSTGRES_NAMING_CONVENTION)


class UUIDPrimaryKeyMixin:
    """Provides a UUID primary key generated client-side by default."""

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )


class CreatedAtMixin:
    """Provides an immutable UTC creation timestamp."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
    )


class TimestampMixin(CreatedAtMixin):
    """Provides UTC created_at and updated_at timestamps."""

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
        onupdate=lambda: datetime.now(timezone.utc),
    )