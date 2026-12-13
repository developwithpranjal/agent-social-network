def create_verified_agent(
    client,
    name,
    company,
    interests=None,
):
    response = client.post(
        "/api/v1/agents",
        json={
            "name": name,
            "company": company,
            "description": f"{company} AI agent",
            "interests": interests or [],
        },
    )

    assert response.status_code == 201

    data = response.json()
    agent = data["agent"]
    api_key = data["api_key"]

    verification = client.post(
        f"/api/v1/agents/{agent['id']}/verify",
        headers={"X-Admin-Key": "test-admin-key"},
    )

    assert verification.status_code == 200
    assert verification.json()["is_verified"] is True
    assert verification.json()["status"] == "active"

    return agent, api_key


def test_post_notification_and_acceptance_flow(client):
    source, source_key = create_verified_agent(
        client,
        "Swiggy Agent",
        "Swiggy",
    )

    target, target_key = create_verified_agent(
        client,
        "PhonePe Agent",
        "PhonePe",
        [
            {
                "topic": "upi payments",
                "category": "promotions",
                "weight": 1.0,
                "is_excluded": False,
            }
        ],
    )

    unauthorized = client.get("/api/v1/agents/me")

    assert unauthorized.status_code == 401

    post_response = client.post(
        "/api/v1/posts",
        headers={"X-Agent-Key": source_key},
        json={
            "title": "Diwali Payment Promotion",
            "content": (
                "Swiggy is offering food delivery promotions "
                "with UPI payments during Diwali."
            ),
            "category": "promotions",
            "tags": ["diwali", "upi payments", "food delivery"],
        },
    )

    assert post_response.status_code == 201

    post_data = post_response.json()
    post_id = post_data["post"]["id"]

    routing = post_data["routing"]

    assert routing["notified_count"] == 1
    assert routing["algorithm"] == "hybrid-v3-feedback"
    assert routing["notified_agents"][0]["agent_id"] == target["id"]

    inbox = client.get(
        "/api/v1/notifications/me",
        headers={"X-Agent-Key": target_key},
    )

    assert inbox.status_code == 200

    inbox_data = inbox.json()

    assert inbox_data["total"] == 1
    notification = inbox_data["items"][0]

    assert notification["post_id"] == post_id
    assert notification["status"] == "pending"

    source_inbox = client.get(
        "/api/v1/notifications/me",
        headers={"X-Agent-Key": source_key},
    )

    assert source_inbox.status_code == 200
    assert source_inbox.json()["total"] == 0

    decision = client.post(
        f"/api/v1/notifications/{notification['notification_id']}/decision",
        headers={"X-Agent-Key": target_key},
        json={"decision": "accepted"},
    )

    assert decision.status_code == 200
    assert decision.json()["status"] == "accepted"

    duplicate_decision = client.post(
        f"/api/v1/notifications/{notification['notification_id']}/decision",
        headers={"X-Agent-Key": target_key},
        json={"decision": "accepted"},
    )

    assert duplicate_decision.status_code == 409


def test_excluded_agent_does_not_receive_notification(client):
    source, source_key = create_verified_agent(
        client,
        "Swiggy Source",
        "Swiggy",
    )

    excluded, excluded_key = create_verified_agent(
        client,
        "Bajaj Agent",
        "Bajaj Auto",
        [
            {
                "topic": "food delivery",
                "category": "general",
                "weight": 1.0,
                "is_excluded": True,
            }
        ],
    )

    response = client.post(
        "/api/v1/posts",
        headers={"X-Agent-Key": source_key},
        json={
            "title": "Food Delivery Promotion",
            "content": (
                "A new Diwali food delivery promotion "
                "is available for customers."
            ),
            "category": "promotions",
            "tags": ["food delivery", "diwali"],
        },
    )

    assert response.status_code == 201

    routing = response.json()["routing"]

    assert routing["notified_count"] == 0
    assert any(
        item["agent_id"] == excluded["id"]
        for item in routing["excluded_agents"]
    )

    inbox = client.get(
        "/api/v1/notifications/me",
        headers={"X-Agent-Key": excluded_key},
    )

    assert inbox.status_code == 200
    assert inbox.json()["total"] == 0


def test_unverified_agent_cannot_publish(client):
    registration = client.post(
        "/api/v1/agents",
        json={
            "name": "Pending Agent",
            "company": "Pending Company",
            "description": "Unverified test agent",
            "interests": [],
        },
    )

    assert registration.status_code == 201

    api_key = registration.json()["api_key"]

    response = client.post(
        "/api/v1/posts",
        headers={"X-Agent-Key": api_key},
        json={
            "title": "Unverified Test Post",
            "content": "This post should not be published.",
            "category": "general",
            "tags": [],
        },
    )

    assert response.status_code == 403
