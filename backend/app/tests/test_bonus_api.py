import asyncio
from time import time

import jwt
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app import email_worker
from app.authorization.configured_policy import denied_actions
from app.main import app
from app.models import EmailJob


def bearer(token):
    return {"Authorization": f"Bearer {token}"}


async def register_and_login(client, name):
    credentials = {"email": f"{name}@example.com", "password": "Long test-only password"}
    response = await client.post("/api/auth/register", json={"name": name, **credentials})
    assert response.status_code == 201, response.text
    login = await client.post("/api/auth/login", json=credentials)
    assert login.status_code == 200, login.text
    return response.json()["data"]["id"], login.json()["data"]["access_token"]


def test_refresh_rotation_requires_matching_session_and_logout_revokes_it(api_database):
    _, settings = api_database

    async def scenario():
        async with (
            AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as owner,
            AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as outsider,
        ):
            _, token = await register_and_login(owner, "owner")
            _, other_token = await register_and_login(outsider, "outsider")
            old_cookie = owner.cookies.get("arth_refresh")
            mismatched = await owner.post("/api/auth/refresh", headers=bearer(other_token))
            assert mismatched.status_code == 401
            assert (await owner.post("/api/auth/refresh")).status_code == 401

            key = settings.secret_key.get_secret_value()
            claims = jwt.decode(token, key, algorithms=["HS256"])
            claims.update(iat=int(time()) - 120, exp=int(time()) - 1)
            expired = jwt.encode(claims, key, algorithm="HS256")
            assert (await owner.get("/api/auth/me", headers=bearer(expired))).status_code == 401

            updated = await owner.post("/api/auth/refresh", headers=bearer(expired))
            assert updated.status_code == 200, updated.text
            assert "HttpOnly" in updated.headers["set-cookie"]
            assert "SameSite=strict" in updated.headers["set-cookie"]
            new_token = updated.json()["data"]["access_token"]
            renewed_cookie = owner.cookies.get("arth_refresh")
            assert new_token != token and renewed_cookie != old_cookie
            replay = await outsider.post("/api/auth/refresh", headers={
                **bearer(expired), "Cookie": f"arth_refresh={old_cookie}",
            })
            assert replay.status_code == 401

            assert (await owner.get("/api/auth/me", headers=bearer(new_token))).status_code == 200
            assert (await owner.post("/api/auth/logout", headers=bearer(new_token))).status_code == 200
            assert owner.cookies.get("arth_refresh") is None
            assert (await owner.post("/api/auth/refresh", headers={
                **bearer(new_token), "Cookie": f"arth_refresh={renewed_cookie}",
            })).status_code == 401

    asyncio.run(scenario())


def test_activity_audit_attachments_and_email_queue(api_database, monkeypatch):
    engine, _ = api_database
    monkeypatch.setenv("SMTP_HOST", "mail.invalid")

    async def scenario():
        async with (
            AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as owner,
            AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as member,
        ):
            _, owner_token = await register_and_login(owner, "owner")
            member_id, member_token = await register_and_login(member, "member")
            owner.headers.update(bearer(owner_token))
            member.headers.update(bearer(member_token))
            project = await owner.post("/api/projects", json={"name": "Project"})
            project_path = f"/api/projects/{project.json()['data']['id']}"
            task = await owner.post(f"{project_path}/tasks", json={"title": "Task"})
            task_path = f"/api/tasks/{task.json()['data']['id']}"
            attachment_path = f"{task_path}/attachments"
            assert (await member.get(f"{project_path}/activity")).status_code == 403
            assert (await member.get(attachment_path)).status_code == 403
            assert (await owner.post(f"{project_path}/members", json={"user_id": member_id})).status_code == 201

            assert (await member.get(f"{project_path}/activity")).status_code == 200
            assert (await member.get(f"{project_path}/audit")).status_code == 403
            assert (await member.post(attachment_path, params={"filename": "denied.txt"},
                                      content=b"denied")).status_code == 403
            assert (await owner.post(attachment_path, params={"filename": "../unsafe"},
                                     content=b"invalid")).status_code == 422
            uploaded = await owner.post(attachment_path, params={"filename": "notes.txt"}, content=b"example")
            assert uploaded.status_code == 201, uploaded.text
            entry = uploaded.json()["data"]
            assert (await member.get(attachment_path)).json()["data"] == [entry]
            file_url = f"{attachment_path}/{entry['id']}"
            downloaded = await member.get(file_url)
            assert downloaded.content == b"example"
            assert downloaded.headers["content-disposition"].startswith("attachment;")
            assert downloaded.headers["x-content-type-options"] == "nosniff"
            assert (await owner.patch(task_path, json={"assignee_id": member_id})).status_code == 200
            assert (await owner.delete(f"{project_path}/members/{member_id}")).status_code == 200
            assert (await member.get(file_url)).status_code == 403
            audit = await owner.get(f"{project_path}/audit")
            assert {event["action"] for event in audit.json()["data"]} >= {
                "project.created", "member.added", "task.created", "attachment.added",
                "task.updated", "member.removed",
            }

    asyncio.run(scenario())
    with Session(engine) as db:
        assert [job.recipient for job in db.scalars(select(EmailJob).order_by(EmailJob.id))] == [
            "member@example.com", "member@example.com",
        ]

    factory = sessionmaker(engine)
    monkeypatch.setattr(email_worker, "get_session_factory", lambda: factory)
    def unavailable(job):
        raise OSError("SMTP unavailable")
    monkeypatch.setattr(email_worker, "deliver", unavailable)
    assert email_worker.process_one()
    with Session(engine) as db:
        job = db.scalars(select(EmailJob).order_by(EmailJob.id)).first()
        assert job.attempts == 1 and job.run_after > int(time())
    delivered = []
    monkeypatch.setattr(email_worker, "deliver", lambda job: delivered.append(job.recipient))
    assert email_worker.process_one()
    assert delivered == ["member@example.com"]
    assert not email_worker.process_one()


def test_policy_configuration_only_adds_denials(api_database, monkeypatch, tmp_path):
    config = tmp_path / "pbac.json"
    config.write_text('{"denied_actions":["project:update"]}', encoding="utf-8")
    monkeypatch.setenv("PBAC_POLICY_FILE", str(config))
    denied_actions.cache_clear()

    async def scenario():
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            _, token = await register_and_login(client, "owner")
            client.headers.update(bearer(token))
            created = await client.post("/api/projects", json={"name": "Original"})
            path = f"/api/projects/{created.json()['data']['id']}"
            denied = await client.put(path, json={"name": "Denied"})
            assert denied.status_code == 403
            assert (await client.get(path)).json()["data"]["name"] == "Original"

    try:
        asyncio.run(scenario())
    finally:
        denied_actions.cache_clear()


def test_dashboard_cache_respects_membership(api_database, monkeypatch):
    class MemoryRedis:
        values = {}

        def get(self, key):
            return self.values.get(key)

        def set(self, key, value, *, ex):
            self.values[key] = value

    # Replace the Redis transport while retaining scope keys and cache behavior.
    from app.services import dashboard
    cache = MemoryRedis()
    monkeypatch.setattr(dashboard, "cache_client", lambda: cache)

    async def scenario():
        async with (
            AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as owner,
            AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as member,
        ):
            _, owner_token = await register_and_login(owner, "owner")
            member_id, member_token = await register_and_login(member, "member")
            owner.headers.update(bearer(owner_token))
            member.headers.update(bearer(member_token))
            project = await owner.post("/api/projects", json={"name": "Private"})
            path = f"/api/projects/{project.json()['data']['id']}/members"
            await owner.post(path, json={"user_id": member_id})
            assert (await member.get("/api/dashboard/stats")).json()["data"]["total_projects"] == 1
            assert cache.values
            await owner.delete(f"{path}/{member_id}")
            assert (await member.get("/api/dashboard/stats")).json()["data"]["total_projects"] == 0

    asyncio.run(scenario())
