import pytest


@pytest.mark.asyncio
async def test_register_and_login_flow(client) -> None:
    register_response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "coach@example.com",
            "password": "password123",
            "full_name": "VitaCoach Demo",
        },
    )
    assert register_response.status_code == 201
    body = register_response.json()
    assert body["access_token"]
    assert body["refresh_token"]
    assert body["token_type"] == "bearer"

    login_response = await client.post(
        "/api/v1/auth/login",
        json={"email": "coach@example.com", "password": "password123"},
    )
    assert login_response.status_code == 200
    tokens = login_response.json()
    assert tokens["token_type"] == "bearer"
    assert tokens["access_token"]
    assert tokens["refresh_token"]
