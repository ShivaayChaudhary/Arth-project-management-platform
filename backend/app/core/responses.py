from typing import Generic, Literal, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class SuccessResponse(BaseModel, Generic[T]):
    success: Literal[True] = True
    data: T


class ValidationIssue(BaseModel):
    location: list[str | int]
    code: str


class ErrorDetails(BaseModel):
    code: str
    message: str
    details: list[ValidationIssue] | None = None


class ErrorResponse(BaseModel):
    success: Literal[False] = False
    error: ErrorDetails


class DeletionResponse(BaseModel):
    id: int
