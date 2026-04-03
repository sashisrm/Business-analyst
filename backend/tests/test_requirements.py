"""
Requirements CRUD tests.
"""

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


@pytest.fixture
async def project_id(auth_client: AsyncClient) -> int:
    resp = await auth_client.post("/projects", json={"name": "Req Test Project"})
    return resp.json()["id"]


async def test_create_requirement(auth_client: AsyncClient, project_id: int):
    resp = await auth_client.post(f"/requirements/{project_id}", json={
        "type": "functional",
        "title": "User login",
        "description": "Users must be able to log in with email and password",
    })
    assert resp.status_code == 201
    data = resp.json()
    assert data["title"] == "User login"
    assert data["type"] == "functional"
    assert data["version"] == 1


async def test_list_requirements(auth_client: AsyncClient, project_id: int):
    await auth_client.post(f"/requirements/{project_id}", json={
        "type": "functional", "title": "FR-001"
    })
    await auth_client.post(f"/requirements/{project_id}", json={
        "type": "non_functional", "title": "NFR-001"
    })
    resp = await auth_client.get(f"/requirements/{project_id}")
    assert resp.status_code == 200
    assert len(resp.json()) >= 2


async def test_update_requirement(auth_client: AsyncClient, project_id: int):
    create = await auth_client.post(f"/requirements/{project_id}", json={
        "type": "functional", "title": "Original"
    })
    req_id = create.json()["id"]
    resp = await auth_client.put(f"/requirements/{project_id}/{req_id}", json={
        "title": "Updated title",
        "status": "approved",
    })
    assert resp.status_code == 200
    data = resp.json()
    assert data["title"] == "Updated title"
    assert data["status"] == "approved"
    assert data["version"] == 2


async def test_delete_requirement(auth_client: AsyncClient, project_id: int):
    create = await auth_client.post(f"/requirements/{project_id}", json={
        "type": "business", "title": "To Delete"
    })
    req_id = create.json()["id"]
    del_resp = await auth_client.delete(f"/requirements/{project_id}/{req_id}")
    assert del_resp.status_code == 204
    list_resp = await auth_client.get(f"/requirements/{project_id}")
    ids = [r["id"] for r in list_resp.json()]
    assert req_id not in ids
