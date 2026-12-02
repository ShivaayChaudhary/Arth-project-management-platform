import hashlib
from os import getenv
from secrets import token_urlsafe
from time import time

import jwt
from fastapi import Request, Response
from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.authorization.policy_engine import authorize
from app.core.config import AuthSettings
from app.core.exceptions import authentication_required
from app.core.security import create_access_token
from app.models import User
from app.models.extensions import RefreshSession
from app.schemas.auth import TokenResponse

COOKIE = "arth_refresh"
TTL = 7 * 24 * 60 * 60
COOKIE_PATH = "/api/auth"


def digest(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def issue_session(db: Session, user: User, settings: AuthSettings, response: Response,
                  expires_at: int | None = None) -> TokenResponse:
    now = int(time())
    expires_at = expires_at if expires_at is not None else now + TTL
    if expires_at <= now:
        raise authentication_required()
    token, ttl = create_access_token(user.id, settings)
    claims = jwt.decode(token, settings.secret_key.get_secret_value(), algorithms=[settings.jwt_algorithm])
    refresh = token_urlsafe(48)
    db.execute(delete(RefreshSession).where(RefreshSession.expires_at <= now))
    db.add(RefreshSession(
        digest=digest(refresh), user_id=user.id, access_id=claims["jti"], expires_at=expires_at
    ))
    db.commit()
    response.set_cookie(
        COOKIE, refresh, max_age=expires_at - now, httponly=True, samesite="strict",
        secure=getenv("SECURE_COOKIES") == "1", path=COOKIE_PATH,
    )
    response.headers["Cache-Control"] = "no-store"
    return TokenResponse(access_token=token, expires_in=ttl)


def rotate_session(
    db: Session, settings: AuthSettings, request: Request, response: Response, access: str
) -> TokenResponse:
    refresh = request.cookies.get(COOKIE)
    if not refresh:
        raise authentication_required()
    try:
        claims = jwt.decode(
            access, settings.secret_key.get_secret_value(), algorithms=[settings.jwt_algorithm],
            options={"verify_exp": False, "require": ["sub", "exp", "iat", "jti"]},
        )
        user_id = int(claims["sub"])
        if not 1 <= user_id <= 2**31 - 1:
            raise ValueError("Invalid subject")
    except (jwt.InvalidTokenError, TypeError, ValueError, OverflowError) as error:
        raise authentication_required() from error
    session = db.execute(
        delete(RefreshSession)
        .where(
            RefreshSession.digest == digest(refresh),
            RefreshSession.user_id == user_id,
            RefreshSession.expires_at > int(time()),
        )
        .returning(RefreshSession.user_id, RefreshSession.expires_at)
    ).one_or_none()
    if session is None:
        raise authentication_required()
    user = db.get(User, session.user_id)
    if user is None:
        raise authentication_required()
    authorize(user, "auth:read_self", user)
    return issue_session(db, user, settings, response, session.expires_at)


def clear_session(db: Session, access_id: str, user_id: int, request: Request, response: Response) -> None:
    refresh = request.cookies.get(COOKIE)
    if refresh:
        removed = db.execute(delete(RefreshSession).where(
            RefreshSession.digest == digest(refresh), RefreshSession.user_id == user_id
        )).rowcount
        if removed:
            response.delete_cookie(COOKIE, path=COOKIE_PATH)
    db.execute(delete(RefreshSession).where(RefreshSession.access_id == access_id))
