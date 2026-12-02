import asyncio
from secrets import token_hex
from time import time
from uuid import uuid4

import jwt
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.main import app
from app.models import RevokedToken, User

PASSWORD = "A test-only passphrase"


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


def test_registration_login_profile_and_logout(api_database):
    engine, settings = api_database

    async def scenario():
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            credentials = {"email": "Mira@Example.com", "password": PASSWORD}
            response = await client.post("/api/auth/register", json={"name": "  Mira  ", **credentials})
            assert response.status_code == 201
            profile = response.json()["data"]
            assert profile["name"] == "Mira"
            assert profile["email"] == "mira@example.com"
            assert set(profile) == {"id", "name", "email", "created_at", "updated_at"}
            assert PASSWORD not in response.text

            duplicate = await client.post("/api/auth/register", json={
                "name": "Duplicate", **credentials, "email": "MIRA@example.com",
            })
            assert duplicate.status_code == 409
            assert duplicate.json()["error"]["code"] == "email_conflict"

            login = await client.post("/api/auth/login", json=credentials)
            assert login.status_code == 200
            assert login.headers["cache-control"] == "no-store"
            issued = login.json()["data"]
            assert issued["token_type"] == "bearer"
            assert issued["expires_in"] == 1800
            token = issued["access_token"]
            claims = jwt.decode(
                token, settings.secret_key.get_secret_value(), algorithms=["HS256"]
            )
            assert claims["sub"] == str(profile["id"])
            assert claims["exp"] - claims["iat"] == issued["expires_in"]
            assert set(claims) == {"sub", "iat", "exp", "jti"}

            second = await client.post("/api/auth/login", json=credentials)
            assert second.status_code == 200
            other_token = second.json()["data"]["access_token"]
            assert other_token != token
            me = await client.get("/api/auth/me", headers=bearer(token))
            assert me.status_code == 200
            assert me.headers["cache-control"] == "no-store"
            assert me.json() == {"success": True, "data": profile}

            logout = await client.post("/api/auth/logout", headers=bearer(token))
            assert logout.status_code == 200
            assert logout.json() == {"success": True, "data": {"message": "Logged out."}}
            for method, path in [("GET", "/api/auth/me"), ("POST", "/api/auth/logout"),
                                 ("GET", "/api/projects")]:
                denied = await client.request(method, path, headers=bearer(token))
                assert denied.status_code == 401
                assert denied.headers["www-authenticate"] == "Bearer"
            other_session = await client.get("/api/auth/me", headers=bearer(other_token))
            assert other_session.json() == {"success": True, "data": profile}

            with Session(engine) as db:
                user = db.scalars(select(User)).one()
                assert user.password_hash.startswith("$argon2id$")
                assert PASSWORD != user.password_hash
                revoked = db.scalars(select(RevokedToken)).one()
                assert (revoked.jti, revoked.expires_at) == (claims["jti"], claims["exp"])

    asyncio.run(scenario())


@pytest.mark.parametrize(("path", "data", "field"), [
    ("/api/auth/register", {"email": "user@example.com", "password": PASSWORD}, "name"),
    ("/api/auth/register", {"name": "  ", "email": "user@example.com", "password": PASSWORD}, "name"),
    ("/api/auth/register", {"name": "User", "email": "invalid", "password": PASSWORD}, "email"),
    ("/api/auth/register", {"name": "User", "email": "user@example.com", "password": "short"}, "password"),
    ("/api/auth/login", {"email": "user@example.com", "password": ""}, "password"),
])
def test_auth_validation_does_not_echo_inputs(api_database, path, data, field):
    async def scenario():
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.post(path, json=data)
            assert response.status_code == 422
            error = response.json()["error"]
            assert error["code"] == "validation_error"
            assert field in {detail["location"][-1] for detail in error["details"]}
            assert all(set(detail) == {"location", "code"} for detail in error["details"])
            assert PASSWORD not in response.text

    asyncio.run(scenario())


def test_unknown_email_and_wrong_password_have_identical_errors(api_database):
    async def scenario():
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            user = {"name": "Mira", "email": "mira@example.com", "password": PASSWORD}
            assert (await client.post("/api/auth/register", json=user)).status_code == 201
            unknown = await client.post("/api/auth/login", json={
                "email": "missing@example.com", "password": PASSWORD,
            })
            wrong = await client.post("/api/auth/login", json={
                "email": user["email"], "password": "incorrect password",
            })
            assert unknown.status_code == wrong.status_code == 401
            assert unknown.json() == wrong.json() == {
                "success": False,
                "error": {"code": "invalid_credentials", "message": "Invalid email or password."},
            }

    asyncio.run(scenario())


@pytest.mark.parametrize("kind", [
    "missing", "other-scheme", "malformed", "expired", "wrong-signature",
    "wrong-algorithm", "missing-claim", "invalid-subject", "invalid-jti", "unknown-user",
])
def test_invalid_sessions_are_rejected(api_database, kind):
    engine, settings = api_database
    with Session(engine) as db:
        user = User(name="Existing", email="existing@example.com", password_hash="unused")
        db.add(user)
        db.flush()
        existing_id = user.id
        db.commit()

    key = settings.secret_key.get_secret_value()
    now = int(time())
    claims = {"sub": str(existing_id), "iat": now - 60, "exp": now + 60, "jti": str(uuid4())}
    if kind == "expired":
        claims["exp"] = now - 1
    elif kind == "missing-claim":
        del claims["jti"]
    elif kind == "invalid-subject":
        claims["sub"] = "not-a-user-id"
    elif kind == "invalid-jti":
        claims["jti"] = "invalid"
    elif kind == "unknown-user":
        claims["sub"] = str(existing_id + 1)

    algorithm = "HS512" if kind == "wrong-algorithm" else "HS256"
    token = jwt.encode(claims, token_hex(64) if kind == "wrong-signature" else key,
                       algorithm=algorithm)
    headers = bearer(token)
    if kind == "missing":
        headers = {}
    elif kind == "other-scheme":
        headers = {"Authorization": f"Basic {token}"}
    elif kind == "malformed":
        headers = bearer("malformed")

    async def scenario():
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/auth/me", headers=headers)
            assert response.status_code == 401
            assert response.headers["www-authenticate"] == "Bearer"
            assert response.json()["error"]["code"] == "authentication_required"

    asyncio.run(scenario())
