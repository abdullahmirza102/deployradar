import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.mark.asyncio
async def test_create_and_update_deployment(client, service_factory):
    service = service_factory("user-api")

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        create_response = await ac.post(
            "/api/deployments",
            json={
                "service_id": service.id,
                "version": "1.2.3",
                "deployed_by": "sarah.chen",
                "deploy_source": "api",
                "environment": "production",
                "status": "running",
                "commit_sha": "abcdef123456",
                "commit_message": "feat: release order sync improvements",
                "branch": "main",
                "config_changes": {"REQUEST_TIMEOUT_MS": "6000"},
            },
        )
        assert create_response.status_code == 201
        deployment_id = create_response.json()["id"]

        patch_response = await ac.patch(
            f"/api/deployments/{deployment_id}/status",
            json={"status": "success"},
        )
        assert patch_response.status_code == 200
        assert patch_response.json()["status"] == "success"

        rollback_response = await ac.post(
            f"/api/deployments/{deployment_id}/rollback",
            json={"triggered_by": "oncall.engineer"},
        )
        assert rollback_response.status_code == 200
        assert rollback_response.json()["success"] is True


def test_list_deployments_filters(client, service_factory):
    service = service_factory("notification-service")

    res = client.post(
        "/api/deployments",
        json={
            "service_id": service.id,
            "version": "3.1.0",
            "deployed_by": "lena.park",
            "environment": "staging",
            "status": "pending",
        },
    )
    assert res.status_code == 201

    list_res = client.get(f"/api/deployments?service_id={service.id}&env=staging&limit=10")
    assert list_res.status_code == 200
    assert len(list_res.json()) >= 1
