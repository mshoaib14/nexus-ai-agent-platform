"""Application settings, loaded from environment variables."""

from functools import lru_cache
from typing import Annotated, Literal, Self

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

_DEV_JWT_SECRET = "dev-only-secret-change-me-0123456789abcdef"  # noqa: S105 - rejected in production
_MIN_JWT_SECRET_LENGTH = 32


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    environment: Literal["development", "test", "production"] = "development"
    log_level: str = "INFO"
    log_json: bool = False

    database_url: str = "postgresql+psycopg://nexus:nexus@localhost:5434/nexus"

    jwt_secret: SecretStr = SecretStr(_DEV_JWT_SECRET)
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = Field(default=60, ge=5, le=24 * 60)

    cors_origins: Annotated[list[str], NoDecode] = ["http://localhost:3000"]
    trust_proxy_headers: bool = False
    rate_limit_auth_per_minute: int = Field(default=10, ge=1)
    rate_limit_tasks_per_minute: int = Field(default=20, ge=1)

    ai_provider: Literal["openai", "offline"] = "offline"
    openai_api_key: SecretStr | None = None
    openai_base_url: str | None = None
    openai_model: str = "gpt-4o-mini"
    ai_temperature: float = Field(default=0.1, ge=0, le=2)
    ai_request_timeout_seconds: float = Field(default=60, gt=0)

    max_agent_steps: int = Field(default=25, ge=2, le=50)
    max_task_input_chars: int = Field(default=20_000, ge=100)

    webhook_timeout_seconds: float = Field(default=10, gt=0)
    # Local development and the demo webhook sink run on private addresses.
    allow_private_webhook_hosts: bool = False

    @model_validator(mode="before")
    @classmethod
    def _split_cors_origins(cls, data: object) -> object:
        if isinstance(data, dict) and isinstance(data.get("cors_origins"), str):
            data["cors_origins"] = [o.strip() for o in data["cors_origins"].split(",") if o.strip()]
        return data

    @model_validator(mode="after")
    def _check_consistency(self) -> Self:
        if self.ai_provider == "openai" and not self.openai_api_key:
            raise ValueError("OPENAI_API_KEY is required when AI_PROVIDER=openai")
        if self.environment == "production":
            secret = self.jwt_secret.get_secret_value()
            if secret == _DEV_JWT_SECRET or len(secret) < _MIN_JWT_SECRET_LENGTH:
                raise ValueError(
                    f"JWT_SECRET must be a random value of at least {_MIN_JWT_SECRET_LENGTH} characters"
                )
            if "*" in self.cors_origins:
                raise ValueError("CORS_ORIGINS cannot contain '*' in production")
            if self.allow_private_webhook_hosts:
                raise ValueError("ALLOW_PRIVATE_WEBHOOK_HOSTS must be false in production")
        return self

    @property
    def uses_language_model(self) -> bool:
        return self.ai_provider == "openai"


@lru_cache
def get_settings() -> Settings:
    return Settings()
