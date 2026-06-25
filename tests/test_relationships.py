import pytest
from httpx import AsyncClient

# Helper helper to sign up and login to retrieve auth header
async def get_auth_headers(client: AsyncClient, username: str, password: str) -> dict:
    signup_payload = {"username": username, "password": password}
    await client.post("/api/v1/auth/signup", json=signup_payload)
    login_payload = {"username": username, "password": password}
    login_res = await client.post("/api/v1/auth/login", data=login_payload)
    token = login_res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}

@pytest.mark.asyncio
async def test_relationship_creation_and_graph(client: AsyncClient):
    """Test relationship CRUD constraints and multi-depth graph compilation."""
    headers = await get_auth_headers(client, "reluser", "relpass")

    # 1. Create three assets
    asset_a = await client.post(
        "/api/v1/assets",
        json={"type": "domain", "value": "parent.org", "source": "test"},
        headers=headers
    )
    asset_b = await client.post(
        "/api/v1/assets",
        json={"type": "subdomain", "value": "blog.parent.org", "source": "test"},
        headers=headers
    )
    asset_c = await client.post(
        "/api/v1/assets",
        json={"type": "ip_address", "value": "8.8.8.8", "source": "test"},
        headers=headers
    )

    id_a = asset_a.json()["data"]["id"]
    id_b = asset_b.json()["data"]["id"]
    id_c = asset_c.json()["data"]["id"]

    # 2. Create relationship: parent.org --[has_subdomain]--> blog.parent.org
    rel_ab_payload = {
        "source_asset_id": id_a,
        "target_asset_id": id_b,
        "relationship_type": "has_subdomain"
    }
    res_rel_ab = await client.post("/api/v1/relationships", json=rel_ab_payload, headers=headers)
    assert res_rel_ab.status_code == 201
    assert res_rel_ab.json()["data"]["relationship_type"] == "has_subdomain"

    # Re-creating the exact same relationship type between same nodes should return 409
    res_rel_dup = await client.post("/api/v1/relationships", json=rel_ab_payload, headers=headers)
    assert res_rel_dup.status_code == 409

    # 3. Create relationship: blog.parent.org --[resolves_to]--> 8.8.8.8
    rel_bc_payload = {
        "source_asset_id": id_b,
        "target_asset_id": id_c,
        "relationship_type": "resolves_to"
    }
    res_rel_bc = await client.post("/api/v1/relationships", json=rel_bc_payload, headers=headers)
    assert res_rel_bc.status_code == 201

    # 4. Fetch graph from parent.org with depth=1 (should return parent.org + blog.parent.org)
    graph_d1_res = await client.get(f"/api/v1/relationships/graph/{id_a}?depth=1")
    assert graph_d1_res.status_code == 200
    graph_d1 = graph_d1_res.json()["data"]

    nodes_d1 = {n["id"] for n in graph_d1["nodes"]}
    assert id_a in nodes_d1
    assert id_b in nodes_d1
    assert id_c not in nodes_d1  # 8.8.8.8 is 2 hops away, shouldn't be included in depth=1

    edges_d1 = {e["relationship_type"] for e in graph_d1["edges"]}
    assert "has_subdomain" in edges_d1
    assert "resolves_to" not in edges_d1

    # 5. Fetch graph from parent.org with depth=2 (should return all 3 assets and both relationships)
    graph_d2_res = await client.get(f"/api/v1/relationships/graph/{id_a}?depth=2")
    assert graph_d2_res.status_code == 200
    graph_d2 = graph_d2_res.json()["data"]

    nodes_d2 = {n["id"] for n in graph_d2["nodes"]}
    assert id_a in nodes_d2
    assert id_b in nodes_d2
    assert id_c in nodes_d2  # 8.8.8.8 is now included

    edges_d2 = {e["relationship_type"] for e in graph_d2["edges"]}
    assert "has_subdomain" in edges_d2
    assert "resolves_to" in edges_d2
