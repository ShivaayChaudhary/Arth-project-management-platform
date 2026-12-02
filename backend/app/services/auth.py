from time import time

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.exceptions import AppError
from app.core.security import AuthenticatedSession, dummy_password_hash, password_hasher
from app.models import User
from app.models.revoked_token import RevokedToken
from app.schemas.auth import LoginRequest, RegisterRequest


def find_user_by_email(db: Session, email: str) -> User | None:
    return db.scalar(select(User).where(User.email == email.lower()))


def register_user(db: Session, registration: RegisterRequest) -> User:
    user = User(
        name=registration.name,
        email=registration.email.lower(),
        password_hash=password_hasher.hash(registration.password.get_secret_value()),
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        if find_user_by_email(db, registration.email) is None:
            raise
        raise AppError(409, "email_conflict", "An account already uses that email.") from exc
    return user


def authenticate_user(db: Session, login: LoginRequest) -> User:
    user = find_user_by_email(db, login.email)
    stored_hash = user.password_hash if user is not None else dummy_password_hash()
    is_valid = password_hasher.verify(login.password.get_secret_value(), stored_hash)
    if user is None or not is_valid:
        raise AppError(
            401, "invalid_credentials", "Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


def revoke_token(db: Session, session: AuthenticatedSession) -> None:
    db.execute(delete(RevokedToken).where(RevokedToken.expires_at <= int(time())))
    db.add(RevokedToken(jti=session.token_id, expires_at=session.expires_at))
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        if db.get(RevokedToken, session.token_id) is None:
            raise
