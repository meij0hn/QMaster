from app.tests.conftest import auth_header, login


async def test_login_success(client):
    tokens = await login(client)
    assert tokens["access_token"]
    assert tokens["refresh_token"]
    assert tokens["token_type"] == "bearer"


async def test_login_wrong_password(client):
    response = await client.post(
        "/api/v1/auth/login", json={"username": "admin", "password": "salah-total"}
    )
    assert response.status_code == 401


async def test_protected_endpoint_requires_token(client):
    response = await client.get("/api/v1/users")
    assert response.status_code == 401


async def test_protected_endpoint_with_token(client):
    tokens = await login(client)
    response = await client.get("/api/v1/users", headers=auth_header(tokens))
    assert response.status_code == 200
    usernames = {user["username"] for user in response.json()}
    assert "admin" in usernames


async def test_user_without_privilege_gets_403(client):
    tokens = await login(client, username="noprava")
    response = await client.get("/api/v1/users", headers=auth_header(tokens))
    assert response.status_code == 403


async def test_refresh_rotates_tokens(client):
    tokens = await login(client)
    response = await client.post(
        "/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]}
    )
    assert response.status_code == 200
    new_tokens = response.json()
    assert new_tokens["refresh_token"] != tokens["refresh_token"]

    # Refresh token lama tidak berlaku lagi (sudah dirotasi)
    response = await client.post(
        "/api/v1/auth/refresh", json={"refresh_token": tokens["refresh_token"]}
    )
    assert response.status_code == 401


async def test_logout_revokes_access_token(client):
    tokens = await login(client)
    response = await client.post("/api/v1/auth/logout", headers=auth_header(tokens))
    assert response.status_code == 200

    response = await client.get("/api/v1/users", headers=auth_header(tokens))
    assert response.status_code == 401
