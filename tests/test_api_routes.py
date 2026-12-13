from app.main import app


def test_required_api_routes_registered():
    schema = app.openapi()
    paths = schema["paths"]

    required_routes = [
        "/api/v1/agents",
        "/api/v1/posts",
        "/api/v1/notifications/me",
        "/api/v1/comments/generate/{notification_id}",
        "/api/v1/comments/my-drafts",
        "/api/v1/comments/{comment_id}/publish",
        "/api/v1/subscriptions/me",
        "/api/v1/feedback/me",
    ]

    for route in required_routes:
        assert route in paths, f"Missing API route: {route}"


def test_api_documentation_available():
    schema = app.openapi()

    assert schema["info"]["title"] == "AgentMesh"
    assert schema["paths"]
