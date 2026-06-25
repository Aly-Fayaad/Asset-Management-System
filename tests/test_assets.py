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
async def test_asset_crud(client: AsyncClient):
    """Test standard single asset CRUD workflow."""
    headers = await get_auth_headers(client, "cruduser", "crudpass")

    # Create Asset
    payload = {
        "type": "domain",
        "value": "google.com",
        "source": "censys",
        "metadata": {"registrar": "gandi"},
        "tags": ["prod", "public"]
    }
    response = await client.post("/api/v1/assets", json=payload, headers=headers)
    assert response.status_code == 201
    asset_data = response.json()["data"]
    asset_id = asset_data["id"]
    assert asset_data["value"] == "google.com"
    assert len(asset_data["tags"]) == 2
    
    tag_names = {t["name"] for t in asset_data["tags"]}
    assert tag_names == {"prod", "public"}

    # Get Asset
    response_get = await client.get(f"/api/v1/assets/{asset_id}")
    assert response_get.status_code == 200
    assert response_get.json()["data"]["value"] == "google.com"

    # Update Asset (performs deep metadata merge and tag list overwrite)
    update_payload = {
        "metadata": {"ip": "8.8.8.8", "registrar": "google_domains"},
        "tags": ["critical"]
    }
    response_put = await client.put(f"/api/v1/assets/{asset_id}", json=update_payload, headers=headers)
    assert response_put.status_code == 200
    updated_data = response_put.json()["data"]
    
    # Metadata registrar should be updated and ip should be added
    assert updated_data["metadata"] == {"registrar": "google_domains", "ip": "8.8.8.8"}
    # Tags should be overridden to 'critical' only
    assert len(updated_data["tags"]) == 1
    assert updated_data["tags"][0]["name"] == "critical"

    # Delete Asset
    response_delete = await client.delete(f"/api/v1/assets/{asset_id}", headers=headers)
    assert response_delete.status_code == 200

    # Get asset after delete should return 404
    response_get_del = await client.get(f"/api/v1/assets/{asset_id}")
    assert response_get_del.status_code == 404

@pytest.mark.asyncio
async def test_bulk_import_and_deduplication(client: AsyncClient):
    """Verify deduplication, tag merging, and deep metadata merging during bulk import."""
    headers = await get_auth_headers(client, "bulkuser", "bulkpass")

    bulk_payload = {
        "assets": [
            {
                "type": "ip_address",
                "value": "1.1.1.1",
                "source": "dns",
                "metadata": {"info": {"owner": "cloudflare", "country": "US"}},
                "tags": ["dns", "anycast"]
            },
            {
                "type": "ip_address",
                "value": "1.1.1.1",
                "source": "shodan",
                "metadata": {"info": {"ports": [53, 443], "country": "IE"}},
                "tags": ["secure", "dns"]
            }
        ]
    }

    # Execute bulk import
    response = await client.post("/api/v1/assets/bulk", json=bulk_payload, headers=headers)
    assert response.status_code == 200
    # First created, second update-merged
    assert response.json()["data"]["created"] == 1
    assert response.json()["data"]["updated"] == 1

    # Fetch the merged asset via value filter
    list_res = await client.get("/api/v1/assets?value_contains=1.1.1.1")
    assert list_res.status_code == 200
    items = list_res.json()["data"]["items"]
    assert len(items) == 1
    merged_asset = items[0]

    # Check tags have merged correctly without duplicates
    merged_tags = {t["name"] for t in merged_asset["tags"]}
    assert merged_tags == {"dns", "anycast", "secure"}

    # Check metadata deep merging behavior
    assert merged_asset["metadata"]["info"] == {
        "owner": "cloudflare",
        "country": "IE",
        "ports": [53, 443]
    }

@pytest.mark.asyncio
async def test_lifecycle_stale_to_active(client: AsyncClient):
    """Test transitions from active to stale, and re-activation on sighting re-import."""
    headers = await get_auth_headers(client, "lifeuser", "lifepass")

    # Create active asset
    create_payload = {
        "type": "service",
        "value": "postgresql",
        "source": "nmap"
    }
    res = await client.post("/api/v1/assets", json=create_payload, headers=headers)
    assert res.status_code == 201
    asset_id = res.json()["data"]["id"]
    assert res.json()["data"]["status"] == "active"

    # Mark as stale
    res_stale = await client.post(f"/api/v1/assets/{asset_id}/stale", headers=headers)
    assert res_stale.status_code == 200
    assert res_stale.json()["data"]["status"] == "stale"

    # Re-importing asset should toggle status back to active
    bulk_payload = {
        "assets": [
            {
                "type": "service",
                "value": "postgresql",
                "source": "nmap"
            }
        ]
    }
    res_bulk = await client.post("/api/v1/assets/bulk", json=bulk_payload, headers=headers)
    assert res_bulk.status_code == 200
    assert res_bulk.json()["data"]["updated"] == 1

    # Fetch again to verify status is active
    res_get = await client.get(f"/api/v1/assets/{asset_id}")
    assert res_get.json()["data"]["status"] == "active"

@pytest.mark.asyncio
async def test_filtering_sorting_pagination(client: AsyncClient):
    """Verify sorting, offset-limits, and multi-parameter filtering."""
    headers = await get_auth_headers(client, "filteruser", "filterpass")

    # Add diverse assets
    bulk_payload = {
        "assets": [
            {"type": "domain", "value": "alpha.org", "source": "test", "tags": ["internal"]},
            {"type": "domain", "value": "beta.net", "source": "test", "tags": ["internal", "external"]},
            {"type": "ip_address", "value": "10.0.0.1", "source": "test", "tags": ["external"]}
        ]
    }
    await client.post("/api/v1/assets/bulk", json=bulk_payload, headers=headers)

    # Filter by type
    res = await client.get("/api/v1/assets?type=domain")
    assert len(res.json()["data"]["items"]) == 2

    # Filter by tag
    res = await client.get("/api/v1/assets?tag=external")
    assert len(res.json()["data"]["items"]) == 2

    # Filter by value_contains substring match
    res = await client.get("/api/v1/assets?value_contains=beta")
    assert len(res.json()["data"]["items"]) == 1
    assert res.json()["data"]["items"][0]["value"] == "beta.net"

    # Sorting by value ASC (10.0.0.1, alpha.org, beta.net)
    res = await client.get("/api/v1/assets?sort_by=value&sort_order=asc")
    values = [item["value"] for item in res.json()["data"]["items"]]
    assert values == ["10.0.0.1", "alpha.org", "beta.net"]

    # Pagination
    res = await client.get("/api/v1/assets?limit=1&offset=1&sort_by=value&sort_order=asc")
    items = res.json()["data"]["items"]
    assert len(items) == 1
    assert items[0]["value"] == "alpha.org"

@pytest.mark.asyncio
async def test_search_assets(client: AsyncClient):
    """Test text search matching value, source, or tags."""
    headers = await get_auth_headers(client, "searchuser", "searchpass")

    bulk_payload = {
        "assets": [
            {"type": "certificate", "value": "cert_auth_999", "source": "letsencrypt", "tags": ["secops"]},
            {"type": "technology", "value": "django_backend", "source": "builtwith", "tags": ["python_dev"]}
        ]
    }
    await client.post("/api/v1/assets/bulk", json=bulk_payload, headers=headers)

    # Search match on value
    res = await client.get("/api/v1/assets/search?q=django")
    assert len(res.json()["data"]["items"]) == 1
    assert res.json()["data"]["items"][0]["value"] == "django_backend"

    # Search match on source
    res = await client.get("/api/v1/assets/search?q=letsencrypt")
    assert len(res.json()["data"]["items"]) == 1
    assert res.json()["data"]["items"][0]["value"] == "cert_auth_999"

    # Search match on tag name
    res = await client.get("/api/v1/assets/search?q=secops")
    assert len(res.json()["data"]["items"]) == 1
