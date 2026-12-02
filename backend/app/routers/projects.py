from fastapi import APIRouter, status

from app.core.responses import DeletionResponse, ErrorResponse, SuccessResponse
from app.core.security import DatabaseSession
from app.routers.dependencies import CurrentUser, PathId
from app.schemas.projects import MemberCreate, MemberResponse, ProjectResponse, ProjectWrite
from app.services import members, projects

router = APIRouter(
    prefix="/api/projects",
    tags=["projects"],
    responses={code: {"model": ErrorResponse} for code in (401, 403, 404, 409, 422)},
)


@router.post("", status_code=status.HTTP_201_CREATED)
def create_project(
    db: DatabaseSession, user: CurrentUser, payload: ProjectWrite
) -> SuccessResponse[ProjectResponse]:
    project = projects.create_project(db, user, payload)
    return SuccessResponse(data=ProjectResponse.model_validate(project))


@router.get("")
def list_projects(db: DatabaseSession, user: CurrentUser) -> SuccessResponse[list[ProjectResponse]]:
    result = projects.list_projects(db, user)
    return SuccessResponse(data=[ProjectResponse.model_validate(project) for project in result])


@router.get("/{project_id}")
def get_project(
    db: DatabaseSession, user: CurrentUser, project_id: PathId
) -> SuccessResponse[ProjectResponse]:
    project = projects.read_project(db, user, project_id)
    return SuccessResponse(data=ProjectResponse.model_validate(project))


@router.put("/{project_id}")
def update_project(
    db: DatabaseSession, user: CurrentUser, project_id: PathId, payload: ProjectWrite
) -> SuccessResponse[ProjectResponse]:
    project = projects.update_project(db, user, project_id, payload)
    return SuccessResponse(data=ProjectResponse.model_validate(project))


@router.delete("/{project_id}")
def delete_project(
    db: DatabaseSession, user: CurrentUser, project_id: PathId
) -> SuccessResponse[DeletionResponse]:
    projects.delete_project(db, user, project_id)
    return SuccessResponse(data=DeletionResponse(id=project_id))


@router.post("/{project_id}/members", status_code=status.HTTP_201_CREATED)
def add_member(
    db: DatabaseSession, user: CurrentUser, project_id: PathId, payload: MemberCreate
) -> SuccessResponse[MemberResponse]:
    member = members.add_member(db, user, project_id, payload.user_id)
    return SuccessResponse(data=MemberResponse.model_validate(member))


@router.get("/{project_id}/members")
def list_members(
    db: DatabaseSession, user: CurrentUser, project_id: PathId
) -> SuccessResponse[list[MemberResponse]]:
    result = members.list_members(db, user, project_id)
    return SuccessResponse(data=[MemberResponse.model_validate(member) for member in result])


@router.delete("/{project_id}/members/{user_id}")
def remove_member(
    db: DatabaseSession, user: CurrentUser, project_id: PathId, user_id: PathId
) -> SuccessResponse[DeletionResponse]:
    members.remove_member(db, user, project_id, user_id)
    return SuccessResponse(data=DeletionResponse(id=user_id))
