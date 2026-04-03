"""
Audit log API tests.
"""

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


async def test_audit_log_empty_initially(auth_client: AsyncClient):
    resp = await auth_client.get("/audit")
    assert resp.status_code == 200
    assert isinstance(resp.json(), list)


async def test_audit_log_requires_auth(client: AsyncClient):
    resp = await client.get("/audit")
    assert resp.status_code == 401


async def test_audit_log_pagination(auth_client: AsyncClient):
    resp = await auth_client.get("/audit?limit=5&offset=0")
    assert resp.status_code == 200
    data = resp.json()
    assert isinstance(data, list)
    assert len(data) <= 5


async def test_audit_log_filter_by_action(auth_client: AsyncClient):
    resp = await auth_client.get("/audit?action=chat")
    assert resp.status_code == 200
    for entry in resp.json():
        assert entry["action"] == "chat"


async def test_audit_log_filter_by_project(auth_client: AsyncClient):
    resp = await auth_client.get("/audit?project_id=1")
    assert resp.status_code == 200
    for entry in resp.json():
        assert entry["project_id"] == 1
