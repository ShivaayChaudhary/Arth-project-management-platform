from functools import lru_cache
from typing import Literal, Self

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class AuthSettings(BaseSettings):
    model_config = SettingsConfigDict(hide_input_in_errors=True)

    secret_key: SecretStr
    jwt_algorithm: Literal["HS256", "HS384", "HS512"] = "HS256"
    access_token_expire_minutes: int = Field(default=30, gt=0, le=1440)

    @model_validator(mode="after")
    def validate_signing_key(self) -> Self:
        minimum_bytes = int(self.jwt_algorithm[2:]) // 8
        if len(self.secret_key.get_secret_value().strip().encode("utf-8")) < minimum_bytes:
            raise ValueError(f"SECRET_KEY must be at least {minimum_bytes} bytes")
        return self


@lru_cache(maxsize=1)
def get_auth_settings() -> AuthSettings:
    return AuthSettings()
