def test_github_webhook_parsing(client):
    payload = {
        "repository": {
            "name": "api-gateway",
            "html_url": "https://github.com/example/api-gateway",
        },
        "deployment": {
            "environment": "production",
            "ref": "v2.1.0",
            "sha": "abc123abc123",
            "description": "release",
        },
        "sender": {"login": "john.doe"},
    }

    response = client.post("/api/webhooks/github", json=payload)
    assert response.status_code == 200
    assert response.json()["status"] == "accepted"


def test_gitlab_webhook_parsing(client):
    payload = {
        "project": {
            "name": "search-service",
            "web_url": "https://gitlab.com/example/search-service",
        },
        "object_attributes": {
            "ref": "v1.9.1",
            "sha": "def456def456",
            "status": "running",
            "detailed_status": "running",
        },
        "user": {"username": "farhan.ali"},
    }

    response = client.post("/api/webhooks/gitlab", json=payload)
    assert response.status_code == 200
    assert response.json()["status"] == "accepted"
