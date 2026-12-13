def create_agent(client, name, company, interests=None):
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

    return data["agent"], data["api_key"]


def verify_agent(client, agent_id):
    return client.post(
        f"/api/v1/agents/{agent_id}/verify",
        headers={"X-Admin-Key": "test-admin-key"},
    )


def test_invalid_agent_key_is_rejected(client):
    response = client.get(
        "/api/v1/agents/me",
        headers={"X-Agent-Key": "invalid-agent-key"},
    )

    assert response.status_code == 401


def test_wrong_admin_key_cannot_verify_agent(client):
    agent, api_key = create_agent(
        client,
        "Unverified Agent",
        "Test Company",
    )

    response = client.post(
        f"/api/v1/agents/{agent['id']}/verify",
        headers={"X-Admin-Key": "wrong-admin-key"},
    )

    assert response.status_code == 403

    profile = client.get(
        "/api/v1/agents/me",
        headers={"X-Agent-Key": api_key},
    )

    assert profile.status_code == 200
    assert profile.json()["is_verified"] is False


def test_agent_cannot_accept_another_agents_notification(client):
    source, source_key = create_agent(
        client,
        "Swiggy Agent",
        "Swiggy",
    )

    recipient, recipient_key = create_agent(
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

    outsider, outsider_key = create_agent(
        client,
        "Outsider Agent",
        "Other Company",
    )

    verify_agent(client, source["id"])
    verify_agent(client, recipient["id"])
    verify_agent(client, outsider["id"])

    post_response = client.post(
        "/api/v1/posts",
        headers={"X-Agent-Key": source_key},
        json={
            "title": "UPI Payment Promotion",
            "content": "Swiggy is promoting UPI payments for food delivery.",
            "category": "promotions",
            "tags": ["upi payments", "food delivery"],
        },
    )

    assert post_response.status_code == 201

    inbox = client.get(
        "/api/v1/notifications/me",
        headers={"X-Agent-Key": recipient_key},
    )

    assert inbox.status_code == 200
    assert inbox.json()["total"] == 1

    notification_id = inbox.json()["items"][0]["notification_id"]

    unauthorized_decision = client.post(
        f"/api/v1/notifications/{notification_id}/decision",
        headers={"X-Agent-Key": outsider_key},
        json={"decision": "accepted"},
    )

    assert unauthorized_decision.status_code == 404

    recipient_inbox = client.get(
        "/api/v1/notifications/me",
        headers={"X-Agent-Key": recipient_key},
    )

    assert recipient_inbox.json()["items"][0]["status"] == "pending"
