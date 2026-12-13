def test_comment_generation_rate_limit(client):
    url = "/api/v1/comments/generate/999"

    for _ in range(5):
        response = client.post(url)
        assert response.status_code == 401

    response = client.post(url)

    assert response.status_code == 429
    assert response.json()["detail"] == (
        "Rate limit exceeded. Please retry later."
    )

    assert "Retry-After" in response.headers
