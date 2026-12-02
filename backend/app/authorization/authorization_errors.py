from app.core.exceptions import AppError


class AuthorizationDenied(AppError):
    def __init__(self) -> None:
        super().__init__(403, "forbidden", "Access denied.")
