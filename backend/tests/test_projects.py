"""
Project CRUD tests.
"""

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


async def test_create_project(auth_client: AsyncClient):
    resp = await auth_client.post("/projects", json={
        "name": "Test Project",
        "description": "A test",
        "domain": "FinTech",
    })
    assert resp.status_code == 201
    data = resp.json()
    assert data["name"] == "Test Project"
    assert data["domain"] == "FinTech"
    assert "id" in data


async def test_list_projects(auth_client: AsyncClient):
    await auth_client.post("/projects", json={"name": "Project A"})
    await auth_client.post("/projects", json={"name": "Project B"})
    resp = await auth_client.get("/projects")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)
    assert len(resp.json()) >= 2


async def test_get_project(auth_client: AsyncClient):
    create_resp = await auth_client.post("/projects", json={"name": "Fetchable"})
    pid = create_resp.json()["id"]
    resp = await auth_client.get(f"/projects/{pid}")
    assert resp.status_code == 200
    assert resp.json()["name"] == "Fetchable"


async def test_get_project_not_found(auth_client: AsyncClient):
    resp = await auth_client.get("/projects/999999")
    assert resp.status_code == 404


async def test_update_project(auth_client: AsyncClient):
    create_resp = await auth_client.post("/projects", json={"name": "Old Name"})
    pid = create_resp.json()["id"]
    resp = await auth_client.put(f"/projects/{pid}", json={"name": "New Name"})
    assert resp.status_code == 200
    assert resp.json()["name"] == "New Name"


async def test_delete_project(auth_client: AsyncClient):
    create_resp = await auth_client.post("/projects", json={"name": "To Delete"})
    pid = create_resp.json()["id"]
    del_resp = await auth_client.delete(f"/projects/{pid}")
    assert del_resp.status_code == 204
    get_resp = await auth_client.get(f"/projects/{pid}")
    assert get_resp.status_code == 404


async def test_project_requires_auth(client: AsyncClient):
    resp = await client.get("/projects")
    assert resp.status_code == 401
