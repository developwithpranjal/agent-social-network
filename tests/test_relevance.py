from types import SimpleNamespace

from app.services.relevance_service import (
    normalize_text,
    topic_similarity,
    score_agent,
    ROUTING_THRESHOLD,
)


def make_interest(
    topic,
    category="general",
    weight=1.0,
    is_excluded=False,
):
    return SimpleNamespace(
        topic=topic,
        category=category,
        weight=weight,
        is_excluded=is_excluded,
    )


def make_post():
    return SimpleNamespace(
        title="Diwali Digital Payments",
        content="Swiggy supports UPI payments for food delivery.",
    )


def test_normalize_text():
    assert normalize_text("UPI Payments!!") == "upi payments"


def test_topic_similarity():
    score = topic_similarity(
        "upi payments",
        "Swiggy accepts UPI payments for orders",
    )

    assert score == 1.0


def test_unrelated_topic_has_zero_similarity():
    score = topic_similarity(
        "automobile",
        "food delivery promotions",
    )

    assert score == 0.0


def test_excluded_interest_blocks_notification():
    agent = SimpleNamespace(
        interests=[
            make_interest(
                topic="food delivery",
                is_excluded=True,
            )
        ]
    )

    score, reasons, excluded = score_agent(
        agent,
        make_post(),
        "promotions",
        ["food delivery"],
        is_subscribed=True,
        feedback_bonus=0.10,
    )

    assert score == 0.0
    assert excluded is True
    assert "Excluded by preference: food delivery" in reasons[0]


def test_subscription_and_feedback_bonus():
    agent = SimpleNamespace(
        interests=[
            make_interest("upi payments")
        ]
    )

    score, reasons, excluded = score_agent(
        agent,
        make_post(),
        "general",
        [],
        is_subscribed=True,
        feedback_bonus=0.05,
    )

    assert score == 0.80
    assert excluded is False
    assert any("Subscribed" in reason for reason in reasons)
    assert any("Historical engagement" in reason for reason in reasons)


def test_routing_threshold():
    assert ROUTING_THRESHOLD == 0.55
def test_semantic_match_works_without_keyword_overlap():
    agent = SimpleNamespace(
        interests=[
            make_interest("digital payment solutions")
        ]
    )

    post = SimpleNamespace(
        title="Festive Checkout Campaign",
        content="Special offers for online shopping",
    )

    score, reasons, excluded = score_agent(
        agent,
        post,
        "general",
        [],
        semantic_scores={
            "digital payment solutions": 0.92
        },
    )

    assert score >= ROUTING_THRESHOLD
    assert excluded is False
    assert any("Semantic interest matched" in reason for reason in reasons)


def test_semantic_exclusion_blocks_notification():
    agent = SimpleNamespace(
        interests=[
            make_interest(
                "vehicle financing",
                is_excluded=True,
            )
        ]
    )

    post = SimpleNamespace(
        title="Digital Payment Campaign",
        content="Mobile transaction offers for customers",
    )

    score, reasons, excluded = score_agent(
        agent,
        post,
        "general",
        [],
        is_subscribed=True,
        feedback_bonus=0.10,
        semantic_scores={
            "vehicle financing": 0.90
        },
    )

    assert score == 0.0
    assert excluded is True
    assert any("semantic exclusion" in reason for reason in reasons)
