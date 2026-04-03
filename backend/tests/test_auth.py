"""
Auth API tests — register, login, /me, invalid credentials.
"""

import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


async def test_register_success(client: AsyncClient):
    resp = await client.post("/auth/register", json={
        "email": "new@example.com",
        "name": "New User",
        "password": "securepass123",
    })
    assert resp.status_code == 201
    data = resp.json()
    assert data["email"] == "new@example.com"
    assert data["name"] == "New User"
    assert "id" in data


async def test_register_duplicate_email(client: AsyncClient):
    payload = {"email": "dup@example.com", "name": "A", "password": "pass"}
    await client.post("/auth/register", json=payload)
    resp = await client.post("/auth/register", json=payload)
    assert resp.status_code == 400
    assert "already registered" in resp.json()["detail"]


async def test_login_success(client: AsyncClient):
    await client.post("/auth/register", json={
        "email": "login@example.com",
        "name": "Login User",
        "password": "mypassword",
    })
    resp = await client.post("/auth/login", data={
        "username": "login@example.com",
        "password": "mypassword",
    })
    assert resp.status_code == 200
    assert "access_token" in resp.json()
    assert resp.json()["token_type"] == "bearer"


async def test_login_wrong_password(client: AsyncClient):
    await client.post("/auth/register", json={
        "email": "wrongpass@example.com",
        "name": "User",
        "password": "correct",
    })
    resp = await client.post("/auth/login", data={
        "username": "wrongpass@example.com",
        "password": "wrong",
    })
    assert resp.status_code == 400


async def test_login_unknown_user(client: AsyncClient):
    resp = await client.post("/auth/login", data={
        "username": "nobody@example.com",
        "password": "anything",
    })
    assert resp.status_code == 400


async def test_me_authenticated(auth_client: AsyncClient):
    resp = await auth_client.get("/auth/me")
    assert resp.status_code == 200
    data = resp.json()
    assert data["email"] == "test@example.com"
    assert "id" in data


async def test_me_unauthenticated(client: AsyncClient):
    resp = await client.get("/auth/me")
    assert resp.status_code == 401


async def test_me_invalid_token(client: AsyncClient):
    client.headers.update({"Authorization": "Bearer not-a-real-token"})
    resp = await client.get("/auth/me")
    assert resp.status_code == 401
    client.headers.pop("Authorization", None)
