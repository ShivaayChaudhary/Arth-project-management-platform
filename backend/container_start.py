import os
import secrets
import subprocess
import sys

from sqlalchemy import URL

from app.authorization.configured_policy import denied_actions
from app.core.config import get_auth_settings


def main() -> None:
    if not os.environ.get("DATABASE_URL"):
        url = URL.create(
            "postgresql+psycopg",
            username=os.environ["POSTGRES_USER"],
            password=os.environ["POSTGRES_PASSWORD"],
            host=os.environ.get("POSTGRES_HOST", "db"),
            port=5432,
            database=os.environ["POSTGRES_DB"],
        )
        os.environ["DATABASE_URL"] = url.render_as_string(hide_password=False)

    if not os.environ.get("SECRET_KEY"):
        os.environ["SECRET_KEY"] = secrets.token_hex(64)
    get_auth_settings()
    denied_actions()

    subprocess.run(["alembic", "upgrade", "head"], check=True)
    os.execvp(sys.argv[1], sys.argv[1:])


if __name__ == "__main__":
    main()
