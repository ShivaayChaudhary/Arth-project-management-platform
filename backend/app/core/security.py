from dataclasses import dataclass
from functools import lru_cache
from time import time
from typing import Annotated
from uuid import UUID, uuid4

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash
from sqlalchemy.orm import Session

from app.core.config import AuthSettings, get_auth_settings
from app.core.exceptions import authentication_required
from app.database.connection import get_db
from app.models import User
from app.models.revoked_token import RevokedToken

password_hasher = PasswordHash.recommended()
bearer_scheme = HTTPBearer(auto_error=False)
DatabaseSession = Annotated[Session, Depends(get_db)]
JWTSettings = Annotated[AuthSettings, Depends(get_auth_settings)]


@lru_cache(maxsize=1)
def dummy_password_hash() -> str:
    return password_hasher.hash(uuid4().hex)


@dataclass(frozen=True)
class AuthenticatedSession:
    user: User
    token_id: str
    expires_at: int


def create_access_token(user_id: int, settings: AuthSettings) -> tuple[str, int]:
    issued_at = int(time())
    ttl_seconds = settings.access_token_expire_minutes * 60
    token = jwt.encode(
        {
            "sub": str(user_id),
            "iat": issued_at,
            "exp": issued_at + ttl_seconds,
            "jti": str(uuid4()),
        },
        settings.secret_key.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )
    return token, ttl_seconds


def get_authenticated_session(
    db: DatabaseSession,
    settings: JWTSettings,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> AuthenticatedSession:
    if credentials is None:
        raise authentication_required()
    try:
        payload = jwt.decode(
            credentials.credentials,
            settings.secret_key.get_secret_value(),
            algorithms=[settings.jwt_algorithm],
            options={"require": ["sub", "iat", "exp", "jti"]},
        )
        user_id = int(payload["sub"])
        token_id = str(UUID(payload["jti"]))
        expires_at = int(payload["exp"])
    except (jwt.InvalidTokenError, TypeError, ValueError, OverflowError) as exc:
        raise authentication_required() from exc
    if not 1 <= user_id <= 2**31 - 1 or db.get(RevokedToken, token_id) is not None:
        raise authentication_required()
    user = db.get(User, user_id)
    if user is None:
        raise authentication_required()
    return AuthenticatedSession(user, token_id, expires_at)


def get_current_user(
    session: Annotated[AuthenticatedSession, Depends(get_authenticated_session)],
) -> User:
    return session.user
