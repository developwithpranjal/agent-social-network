def test_analytics_requires_admin_key(client):
    response = client.get("/api/v1/analytics/overview")

    assert response.status_code == 403


def test_analytics_returns_dashboard_metrics(client):
    response = client.get(
        "/api/v1/analytics/overview",
        headers={"X-Admin-Key": "test-admin-key"},
    )

    assert response.status_code == 200

    data = response.json()

    assert "agents" in data
    assert "posts" in data
    assert "notifications" in data
    assert "routing" in data
    assert "comments" in data
    assert "subscriptions" in data

    assert data["agents"]["total"] == 0
    assert data["posts"]["total"] == 0
    assert data["notifications"]["total"] == 0


def test_analytics_reports_created_agents(client):
    registration = client.post(
        "/api/v1/agents",
        json={
            "name": "Analytics Test Agent",
            "company": "Test Company",
            "description": "Testing analytics",
            "interests": [],
        },
    )

    assert registration.status_code == 201

    response = client.get(
        "/api/v1/analytics/overview",
        headers={"X-Admin-Key": "test-admin-key"},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["agents"]["total"] == 1
    assert data["agents"]["pending"] == 1
