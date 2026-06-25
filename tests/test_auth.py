import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_signup_and_login(client: AsyncClient):
    """Test user registration and login workflows."""
    signup_payload = {"username": "testuser", "password": "testpassword"}
    response = await client.post("/api/v1/auth/signup", json=signup_payload)
    assert response.status_code == 201
    json_data = response.json()
    assert json_data["status"] == "success"
    assert json_data["data"]["username"] == "testuser"
    assert "id" in json_data["data"]

    # Re-registering the same username should fail
    response_dup = await client.post("/api/v1/auth/signup", json=signup_payload)
    assert response_dup.status_code == 409
    assert response_dup.json()["status"] == "error"

    # Login to retrieve token (form data format)
    login_payload = {"username": "testuser", "password": "testpassword"}
    response_login = await client.post("/api/v1/auth/login", data=login_payload)
    assert response_login.status_code == 200
    token_data = response_login.json()
    assert "access_token" in token_data
    assert token_data["token_type"] == "bearer"

@pytest.mark.asyncio
async def test_protected_routes(client: AsyncClient):
    """Verify that write operations require token validation."""
    asset_payload = {
        "type": "domain",
        "value": "example.com",
        "source": "shodan",
        "metadata": {"port": 80}
    }
    
    # Try POST without authorization header
    response = await client.post("/api/v1/assets", json=asset_payload)
    assert response.status_code == 401

    # Create account and login
    signup_payload = {"username": "secureuser", "password": "securepassword"}
    await client.post("/api/v1/auth/signup", json=signup_payload)
    
    login_res = await client.post("/api/v1/auth/login", data={"username": "secureuser", "password": "securepassword"})
    token = login_res.json()["access_token"]
    
    # Perform write with auth token
    headers = {"Authorization": f"Bearer {token}"}
    response_auth = await client.post("/api/v1/assets", json=asset_payload, headers=headers)
    assert response_auth.status_code == 201
    assert response_auth.json()["data"]["value"] == "example.com"
