"""Application settings loaded from environment variables."""

from functools import lru_cache
import secrets
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_EPHEMERAL_JWT_SECRET = secrets.token_urlsafe(48)
_EPHEMERAL_QR_SECRET = secrets.token_urlsafe(48)
_PLACEHOLDER_PREFIXES = ("CHANGE_ME", "REPLACE_ME", "dev-secret", "secret")


class Settings(BaseSettings):
    """Runtime configuration for MediSense AI backend."""

    model_config = SettingsConfigDict(
        env_file=(".env", "backend/.env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    APP_NAME: str = "MediSense AI Backend"
    APP_ENV: Literal["development", "test", "staging", "production"] = "development"
    DEBUG: bool = False
    API_V1_PREFIX: str = "/api/v1"

    DATABASE_URL: str = "postgresql+psycopg://postgres:postgres@localhost:5432/medisense_ai"
    JWT_SECRET_KEY: str = Field(default="")
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=60, ge=5, le=1440)

    QR_SIGNING_SECRET: str = Field(default="")
    QR_TOKEN_EXPIRE_MINUTES: int = Field(default=15, ge=1, le=1440)

    CORS_ORIGINS: list[str] = Field(
        default_factory=lambda: [
            "http://localhost:3000",
            "http://localhost:5173",
            "http://127.0.0.1:3000",
            "http://127.0.0.1:5173",
        ]
    )

    UPLOAD_DIR: str = "backend/uploads"
    MAX_UPLOAD_SIZE_MB: int = Field(default=10, ge=1, le=50)

    LOCATION_PROVIDER: Literal["osm", "google"] = "osm"
    OSM_NOMINATIM_URL: str = "https://nominatim.openstreetmap.org"
    OSM_OVERPASS_URL: str = "https://overpass-api.de/api/interpreter"
    OSM_USER_AGENT: str = "MediSenseAI-Nexora/1.0"
    GOOGLE_MAPS_API_KEY: str = ""

    RAZORPAY_KEY_ID: str = ""
    RAZORPAY_KEY_SECRET: str = ""
    RAZORPAY_WEBHOOK_SECRET: str = ""
    ALLOW_SANDBOX_PAYMENTS: bool = True

    NOTIFICATION_PROVIDER: Literal["in_app", "email", "sms"] = "in_app"

    @model_validator(mode="after")
    def _validate_secrets(self) -> "Settings":
        jwt_invalid = (
            not self.JWT_SECRET_KEY
            or self.JWT_SECRET_KEY.startswith(_PLACEHOLDER_PREFIXES)
        )
        qr_invalid = (
            not self.QR_SIGNING_SECRET
            or self.QR_SIGNING_SECRET.startswith(_PLACEHOLDER_PREFIXES)
        )

        if self.APP_ENV in {"staging", "production"}:
            if jwt_invalid:
                raise ValueError(
                    "JWT_SECRET_KEY must be set to a strong secret in staging/production."
                )
            if qr_invalid:
                raise ValueError(
                    "QR_SIGNING_SECRET must be set to a strong secret in staging/production."
                )
        else:
            if jwt_invalid:
                self.JWT_SECRET_KEY = _EPHEMERAL_JWT_SECRET
            if qr_invalid:
                self.QR_SIGNING_SECRET = _EPHEMERAL_QR_SECRET

        return self

    @property
    def razorpay_configured(self) -> bool:
        return bool(self.RAZORPAY_KEY_ID and self.RAZORPAY_KEY_SECRET)


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()