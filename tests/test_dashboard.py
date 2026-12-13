def test_dashboard_page_loads(client):
    response = client.get("/dashboard")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "AgentMesh | Admin Dashboard" in response.text


def test_dashboard_contains_analytics_connection(client):
    response = client.get("/dashboard")

    assert response.status_code == 200
    assert "/api/v1/analytics/overview" in response.text
    assert "X-Admin-Key" in response.text
    assert "Load Analytics" in response.text
