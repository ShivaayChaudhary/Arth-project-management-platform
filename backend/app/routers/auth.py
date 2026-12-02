from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from app.authorization.policy_engine import authorize
from app.core.responses import ErrorResponse, SuccessResponse
from app.core.security import (
    AuthenticatedSession,
    DatabaseSession,
    JWTSettings,
    create_access_token,
    get_authenticated_session,
    get_current_user,
)
from app.models import User
from app.schemas.auth import LoginRequest, LogoutResponse, RegisterRequest, TokenResponse, UserResponse
from app.services.auth import authenticate_user, register_user, revoke_token

router = APIRouter(prefix="/api/auth", tags=["authentication"])

AUTH_ERRORS = {
    401: {"model": ErrorResponse},
    403: {"model": ErrorResponse},
}


@router.post(
    "/register", status_code=status.HTTP_201_CREATED,
    responses={409: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
)
def register(payload: RegisterRequest, db: DatabaseSession) -> SuccessResponse[UserResponse]:
    user = register_user(db, payload)
    return SuccessResponse(data=UserResponse.model_validate(user))


@router.post(
    "/login", responses={401: {"model": ErrorResponse}, 422: {"model": ErrorResponse}}
)
def login(
    payload: LoginRequest, db: DatabaseSession, settings: JWTSettings, response: Response
) -> SuccessResponse[TokenResponse]:
    user = authenticate_user(db, payload)
    token, expires_in = create_access_token(user.id, settings)
    response.headers["Cache-Control"] = "no-store"
    return SuccessResponse(data=TokenResponse(access_token=token, expires_in=expires_in))


@router.post("/logout", responses=AUTH_ERRORS)
def logout(
    db: DatabaseSession,
    session: Annotated[AuthenticatedSession, Depends(get_authenticated_session)],
) -> SuccessResponse[LogoutResponse]:
    authorize(session.user, "auth:logout", session.user)
    revoke_token(db, session)
    return SuccessResponse(data=LogoutResponse())


@router.get("/me", responses=AUTH_ERRORS)
def me(
    user: Annotated[User, Depends(get_current_user)], response: Response
) -> SuccessResponse[UserResponse]:
    authorize(user, "auth:read_self", user)
    response.headers["Cache-Control"] = "no-store"
    return SuccessResponse(data=UserResponse.model_validate(user))
