from os import environ
from pathlib import Path

from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.core.exceptions import AppError
from app.main import app

dist = Path(environ["ARTH_FRONTEND_DIST"])
index = dist / "index.html"
if not index.is_file():
    raise RuntimeError("The compiled frontend is missing index.html.")

app.mount("/assets", StaticFiles(directory=dist / "assets"), name="frontend-assets")


@app.api_route("/{path:path}", methods=["GET", "HEAD"], include_in_schema=False)
def frontend(path: str) -> FileResponse:
    if path == "api" or path.startswith("api/"):
        raise AppError(404, "not_found", "Not Found")
    return FileResponse(index, headers={"Cache-Control": "no-cache"})
