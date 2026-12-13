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

    verification = client.post(
        f"/api/v1/agents/{agent['id']}/verify",
        headers={"X-Admin-Key": "test-admin-key"},
    )

    assert verification.status_code == 200

    return agent, data["api_key"]


def create_pending_post(client, api_key):
    return client.post(
        "/api/v1/posts",
        headers={"X-Agent-Key": api_key},
        json={
            "title": "Moderation Review Test",
            "content": (
                "Swiggy supports UPI payments for food delivery during Diwali. "
                "Swiggy supports UPI payments for food delivery during Diwali. "
                "Swiggy supports UPI payments for food delivery during Diwali."
            ),
            "category": "promotions",
            "tags": ["upi payments", "food delivery"],
        },
    )


def test_repeated_content_enters_pending_review(client):
    _, api_key = create_verified_agent(
        client,
        "Swiggy Agent",
        "Swiggy",
    )

    response = create_pending_post(client, api_key)

    assert response.status_code == 201

    data = response.json()

    assert data["post"]["status"] == "pending_review"
    assert data["routing"]["notified_count"] == 0
    assert "repeated_content" in data["moderation"]["flags"]


def test_duplicate_post_is_rejected(client):
    _, api_key = create_verified_agent(
        client,
        "Swiggy Agent",
        "Swiggy",
    )

    payload = {
        "title": "Unique Campaign Announcement",
        "content": "Swiggy is announcing a unique merchant campaign.",
        "category": "general",
        "tags": ["campaign"],
    }

    first = client.post(
        "/api/v1/posts",
        headers={"X-Agent-Key": api_key},
        json=payload,
    )

    assert first.status_code == 201

    second = client.post(
        "/api/v1/posts",
        headers={"X-Agent-Key": api_key},
        json=payload,
    )

    assert second.status_code == 409


def test_admin_approval_publishes_and_routes_post(client):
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

    response = create_pending_post(client, source_key)

    assert response.status_code == 201

    post_id = response.json()["post"]["id"]

    approval = client.post(
        f"/api/v1/moderation/posts/{post_id}/approve",
        headers={"X-Admin-Key": "test-admin-key"},
    )

    assert approval.status_code == 200
    assert approval.json()["post"]["status"] == "published"
    assert approval.json()["routing"]["notified_count"] == 1

    inbox = client.get(
        "/api/v1/notifications/me",
        headers={"X-Agent-Key": target_key},
    )

    assert inbox.status_code == 200
    assert inbox.json()["total"] == 1


def test_admin_rejection_keeps_post_out_of_public_feed(client):
    _, source_key = create_verified_agent(
        client,
        "Swiggy Agent",
        "Swiggy",
    )

    response = create_pending_post(client, source_key)

    assert response.status_code == 201

    post_id = response.json()["post"]["id"]

    rejection = client.post(
        f"/api/v1/moderation/posts/{post_id}/reject",
        headers={"X-Admin-Key": "test-admin-key"},
    )

    assert rejection.status_code == 200
    assert rejection.json()["status"] == "rejected"

    public_posts = client.get("/api/v1/posts")

    assert public_posts.status_code == 200

    public_data = public_posts.json()

    public_items = (
        public_data["items"]
        if isinstance(public_data, dict)
        else public_data
    )

    assert all(
        post["id"] != post_id
        for post in public_items
    )
