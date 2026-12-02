from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status
from fastapi.security import HTTPAuthorizationCredentials

from app.authorization.policy_engine import authorize
from app.core.exceptions import authentication_required
from app.core.responses import ErrorResponse, SuccessResponse
from app.core.security import (
    AuthenticatedSession,
    DatabaseSession,
    JWTSettings,
    bearer_scheme,
    get_authenticated_session,
    get_current_user,
)
from app.models import User
from app.schemas.auth import LoginRequest, LogoutResponse, RegisterRequest, TokenResponse, UserResponse
from app.services.refresh import clear_session, issue_session, rotate_session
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
    return SuccessResponse(data=issue_session(db, user, settings, response))


@router.post("/refresh", responses=AUTH_ERRORS)
def refresh(
    db: DatabaseSession, settings: JWTSettings, request: Request, response: Response,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> SuccessResponse[TokenResponse]:
    if credentials is None:
        raise authentication_required()
    return SuccessResponse(data=rotate_session(db, settings, request, response, credentials.credentials))


@router.post("/logout", responses=AUTH_ERRORS)
def logout(
    db: DatabaseSession, request: Request, response: Response,
    session: Annotated[AuthenticatedSession, Depends(get_authenticated_session)],
) -> SuccessResponse[LogoutResponse]:
    authorize(session.user, "auth:logout", session.user)
    clear_session(db, session.token_id, session.user.id, request, response)
    revoke_token(db, session)
    return SuccessResponse(data=LogoutResponse())


@router.get("/me", responses=AUTH_ERRORS)
def me(
    user: Annotated[User, Depends(get_current_user)], response: Response
) -> SuccessResponse[UserResponse]:
    authorize(user, "auth:read_self", user)
    response.headers["Cache-Control"] = "no-store"
    return SuccessResponse(data=UserResponse.model_validate(user))
