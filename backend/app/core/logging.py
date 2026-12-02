import logging
from collections.abc import Awaitable, Callable

from fastapi import Request, Response

logger = logging.getLogger("arth.api")


def configure_logging() -> None:
    logger.setLevel(logging.INFO)
    if not logger.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
        logger.addHandler(handler)
    logger.propagate = False


def route_template(request: Request) -> str:
    return getattr(request.scope.get("route"), "path", "<unmatched>")


async def log_request(
    request: Request, call_next: Callable[[Request], Awaitable[Response]]
) -> Response:
    response = await call_next(request)
    level = logging.WARNING if response.status_code >= 400 else logging.INFO
    logger.log(level, "%s %s %d", request.method, route_template(request), response.status_code)
    return response
