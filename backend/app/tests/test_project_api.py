import asyncio

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.main import app
from app.models import User


@pytest.fixture
def accounts(api_database):
    engine, settings = api_database
    with Session(engine, expire_on_commit=False) as db:
        users = [
            User(name=name, email=f"{name}@example.com", password_hash="unused")
            for name in ("owner", "member", "outsider")
        ]
        db.add_all(users)
        db.commit()
        actors = {}
        for user in users:
            token, _ = create_access_token(user.id, settings)
            actors[user.name] = (user.id, {"Authorization": f"Bearer {token}"})

    return actors


@pytest.fixture
def api(accounts):
    async def request(client, method, path, actor, expected=200, **kwargs):
        headers = accounts[actor][1] if actor else {}
        response = await client.request(method, path, headers=headers, **kwargs)
        assert response.status_code == expected, response.text
        body = response.json()
        assert body["success"] is (expected < 400)
        return body["data"] if expected < 400 else body["error"]

    return request


def test_project_membership_and_task_workflow(accounts, api):
    async def scenario():
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            async def req(method, path, actor="owner", expected=200, **kwargs):
                return await api(client, method, path, actor, expected, **kwargs)

            await req("GET", "/api/projects", None, 401)
            project = await req("POST", "/api/projects", expected=201, json={"name": "Project"})
            path = f"/api/projects/{project['id']}"
            member_id, _ = accounts["member"]
            owner_id, _ = accounts["owner"]
            assert await req("GET", "/api/projects") == [project]
            assert (await req("GET", f"{path}/members"))[0]["user_id"] == owner_id
            await req("GET", path, "outsider", 403)
            await req("GET", f"{path}/members", "outsider", 403)
            await req("POST", f"{path}/tasks", "outsider", 403, json={"title": "Denied"})
            assert (await req("PUT", path, json={"name": "Renamed"}))["name"] == "Renamed"
            await req("POST", f"{path}/members", expected=201, json={"user_id": member_id})
            await req("POST", f"{path}/members", expected=409, json={"user_id": member_id})
            await req("POST", f"{path}/members", "member", 403, json={"user_id": owner_id})
            await req("DELETE", f"{path}/members/{owner_id}", expected=409)
            assert len(await req("GET", f"{path}/members", "member")) == 2
            await req("PUT", path, "member", 403, json={"name": "Denied"})
            await req("DELETE", path, "member", 403)

            await req("POST", f"{path}/tasks", expected=422, json={
                "title": "Outside assignment", "assignee_id": accounts["outsider"][0],
            })
            task = await req(
                "POST", f"{path}/tasks", "member", 201,
                json={"title": "Task", "assignee_id": owner_id},
            )
            task_path = f"/api/tasks/{task['id']}"
            await req("GET", task_path, "outsider", 403)
            assert (await req("GET", f"{path}/tasks", "member"))["total"] == 1
            await req("PATCH", task_path, "member", 403, json={"status": "Completed"})
            await req("PATCH", task_path, "member", 422, json={"title": None})
            await req("PUT", task_path, "member", 403, json={
                "title": "Invalid", "description": "Done", "status": "Completed",
            })
            replaced = await req("PUT", task_path, "member", json={
                "title": "Replaced", "assignee_id": owner_id,
            })
            assert replaced["title"] == "Replaced"
            completed = await req("PATCH", task_path, json={
                "description": "Done", "status": "Completed",
            })
            assert completed["status"] == "Completed"
            await req("PATCH", task_path, "member", 403, json={"description": "  "})
            await req("DELETE", task_path, expected=403)
            assert (await req("GET", task_path, "member"))["description"] == "Done"

            todo = await req("POST", f"{path}/tasks", expected=201, json={
                "title": "Open work", "assignee_id": member_id,
            })
            todo_path = f"/api/tasks/{todo['id']}"
            await req("DELETE", todo_path, "member", 403)
            await req("DELETE", f"{path}/members/{member_id}")
            await req("GET", path, "member", 403)
            await req("PATCH", task_path, "member", 403, json={"title": "Blocked"})
            assert (await req("GET", todo_path))["assignee_id"] is None
            await req("DELETE", todo_path)
            await req("DELETE", path)
            await req("GET", task_path, expected=404)

    asyncio.run(scenario())


def test_task_filters_and_dashboard_respect_project_visibility(accounts, api):
    async def scenario():
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            async def req(method, path, actor="owner", expected=200, **kwargs):
                return await api(client, method, path, actor, expected, **kwargs)

            public = await req("POST", "/api/projects", expected=201, json={"name": "Visible"})
            hidden = await req("POST", "/api/projects", "outsider", 201, json={"name": "Private"})
            await req("POST", "/api/projects", expected=201, json={"name": "Empty"})
            path = f"/api/projects/{public['id']}/tasks"
            for title, priority in [("Fix 100% path", "High"), ("Second", "High"), ("Third", "Low")]:
                await req("POST", path, expected=201, json={
                    "title": title, "description": "fix lower case", "priority": priority,
                })
            await req("POST", path, expected=201, json={
                "title": "Done", "description": "Complete", "status": "Completed",
                "assignee_id": accounts["owner"][0],
            })
            await req("POST", f"/api/projects/{hidden['id']}/tasks", "outsider", 201, json={
                "title": "Fix hidden", "priority": "High",
            })

            page = await req("GET", "/api/tasks", params={
                "search": "FIX", "status": "Todo", "priority": "High",
                "project_id": public["id"], "limit": 1, "page": 2,
            })
            assert page["total"] == 2 and page["items"][0]["title"] == "Fix 100% path"
            assert (await req("GET", "/api/tasks", params={"search": "%"}))["total"] == 1
            assert (await req("GET", "/api/tasks", params={"page": 100}))["total"] == 4
            assert (await req("GET", "/api/tasks", params={"project_id": hidden["id"]}))["total"] == 0
            assert (await req("GET", "/api/tasks", params={"status": "Todo", "priority": "High"}))["total"] == 2
            await req("GET", f"/api/projects/{hidden['id']}/tasks", expected=403)
            assert await req("GET", "/api/dashboard/stats") == {
                "total_projects": 2, "active_projects": 1, "total_tasks": 4,
                "completed_tasks": 1, "pending_tasks": 3,
            }

    asyncio.run(scenario())


def test_task_mutation_checks_current_permissions_and_preserves_denied_state(accounts, api):
    async def scenario():
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            async def req(method, path, actor="owner", expected=200, **kwargs):
                return await api(client, method, path, actor, expected, **kwargs)

            project = await req("POST", "/api/projects", expected=201, json={"name": "Example"})
            path = f"/api/projects/{project['id']}"
            member_id = accounts["member"][0]
            outsider_id = accounts["outsider"][0]
            await req("POST", f"{path}/members", expected=201, json={"user_id": member_id})
            await req("POST", f"{path}/members", expected=201, json={"user_id": outsider_id})
            await req("DELETE", f"{path}/members/{outsider_id}", "member", 403)

            denied_completion = await req("POST", f"{path}/tasks", "member", 403, json={
                "title": "Missing assignee", "description": "Details", "status": "Completed",
            })
            assert denied_completion["code"] == "forbidden"
            assert (await req("GET", f"{path}/tasks"))["items"] == []

            initial = await req("POST", f"{path}/tasks", "member", 201, json={
                "title": "Ready", "description": "All required details",
                "assignee_id": outsider_id, "status": "In Progress", "priority": "High",
            })
            task = f"/api/tasks/{initial['id']}"
            await req("DELETE", task, expected=403)
            await req("PATCH", task, expected=403, json={"assignee_id": accounts["owner"][0]})
            assert await req("GET", task) == initial
            complete = await req("PATCH", task, "outsider", json={"status": "Completed"})
            assert complete["status"] == "Completed"
            await req("DELETE", f"{path}/members/{outsider_id}")
            historical = await req("GET", task)
            assert historical["assignee_id"] == outsider_id
            await req("PATCH", task, "outsider", 403, json={"title": "No access"})
            await req("PATCH", task, "member", 422, json={"status": "Todo"})
            assert (await req("GET", task))["status"] == "Completed"
            reopened = await req("PATCH", task, "member", json={"status": "Todo", "assignee_id": None})
            assert reopened["assignee_id"] is None and reopened["status"] == "Todo"
            await req("DELETE", task)
            await req("DELETE", task, expected=404)

    asyncio.run(scenario())


@pytest.mark.parametrize("params", [
    {"page": 0}, {"limit": 0}, {"limit": 101}, {"project_id": -1},
    {"status": "Blocked"}, {"priority": "Urgent"}, {"search": "x" * 256},
])
def test_invalid_task_filters_are_rejected(api, params):
    async def scenario():
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            error = await api(client, "GET", "/api/tasks", "owner", 422, params=params)
            assert error["code"] == "validation_error"
            assert error["details"][0]["location"][-1] == next(iter(params))

    asyncio.run(scenario())
