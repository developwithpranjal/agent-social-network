import re

from app.models import (
    Agent,
    AgentSubscription,
    RoutingDecision,
    Notification
)

from app.services.feedback_service import (
    get_category_feedback_adjustments
)


ROUTING_THRESHOLD = 0.55
CATEGORY_WEIGHT = 0.35
TOPIC_WEIGHT = 0.65
SUBSCRIPTION_BONUS = 0.10
ALGORITHM_VERSION = "hybrid-v3-feedback"


def normalize_text(value):
    value = str(value or "").lower()

    return re.sub(
        r"[^a-z0-9]+",
        " ",
        value
    ).strip()


def topic_similarity(topic, target_text):
    normalized_topic = normalize_text(topic)
    normalized_target = normalize_text(target_text)

    if not normalized_topic or not normalized_target:
        return 0.0

    padded_topic = f" {normalized_topic} "
    padded_target = f" {normalized_target} "

    if padded_topic in padded_target:
        return 1.0

    topic_words = set(normalized_topic.split())
    target_words = set(normalized_target.split())

    if not topic_words:
        return 0.0

    overlap = len(topic_words & target_words)
    similarity = overlap / len(topic_words)

    if similarity < 0.5:
        return 0.0

    return similarity


def score_agent(
    agent,
    post,
    category,
    tags,
    is_subscribed=False,
    feedback_bonus=0.0
):
    interests = agent.interests

    target_text = " ".join([
        post.title,
        post.content,
        " ".join(tags),
        category
    ])

    positive_interests = [
        interest
        for interest in interests
        if not interest.is_excluded
    ]

    excluded_interests = [
        interest
        for interest in interests
        if interest.is_excluded
    ]

    reasons = []

    for interest in excluded_interests:
        category_match = (
            interest.category.lower() == category.lower()
            and interest.category.lower() != "general"
        )

        similarity = topic_similarity(
            interest.topic,
            target_text
        )

        if category_match or similarity >= 0.5:
            reason = f"Excluded by preference: {interest.topic}"

            if category_match:
                reason += " (category exclusion)"

            return 0.0, [reason], True

    best_topic_score = 0.0
    best_topic = None

    for interest in positive_interests:
        similarity = topic_similarity(
            interest.topic,
            target_text
        )

        weighted_similarity = (
            similarity * min(max(interest.weight, 0.0), 1.0)
        )

        if weighted_similarity > best_topic_score:
            best_topic_score = weighted_similarity
            best_topic = interest.topic

    category_match = any(
        interest.category.lower() == category.lower()
        and interest.category.lower() != "general"
        for interest in positive_interests
    )

    category_score = (
        CATEGORY_WEIGHT if category_match else 0.0
    )

    topic_score = TOPIC_WEIGHT * best_topic_score

    final_score = min(
        1.0,
        category_score + topic_score
    )

    if category_match:
        reasons.append(
            f"Category matched: {category}"
        )

    if best_topic and best_topic_score > 0:
        reasons.append(
            f"Interest matched: {best_topic}"
        )

    if is_subscribed:
        final_score += SUBSCRIPTION_BONUS
        reasons.append(
            f"Subscribed to post author: +{SUBSCRIPTION_BONUS}"
        )

    if feedback_bonus > 0:
        final_score += feedback_bonus
        reasons.append(
            f"Historical engagement bonus: +{feedback_bonus}"
        )

    final_score = min(1.0, final_score)

    if not reasons:
        reasons.append(
            "No sufficiently relevant interest was found."
        )

    return round(final_score, 4), reasons, False


def route_post(db, post, author):
    category = post.metadata_json.get(
        "category",
        "general"
    )

    tags = [
        item.tag
        for item in post.tags
    ]

    candidates = db.query(Agent).filter(
        Agent.status == "active",
        Agent.is_verified.is_(True),
        Agent.id != author.id
    ).all()

    candidate_ids = [
        agent.id for agent in candidates
    ]

    subscribed_agent_ids = set()

    if candidate_ids:
        subscriptions = (
            db.query(AgentSubscription.subscriber_agent_id)
            .filter(
                AgentSubscription.target_agent_id == author.id,
                AgentSubscription.subscriber_agent_id.in_(candidate_ids)
            )
            .all()
        )

        subscribed_agent_ids = {
            row[0] for row in subscriptions
        }

    feedback_adjustments = get_category_feedback_adjustments(
        db,
        candidate_ids,
        category
    )

    notified_agents = []
    excluded_agents = []
    rejected_agents = []

    for agent in candidates:
        is_subscribed = agent.id in subscribed_agent_ids

        feedback = feedback_adjustments.get(
            agent.id,
            {"bonus": 0.0, "samples": 0}
        )

        feedback_bonus = feedback["bonus"]

        score, reasons, excluded = score_agent(
            agent,
            post,
            category,
            tags,
            is_subscribed=is_subscribed,
            feedback_bonus=feedback_bonus
        )

        if excluded:
            outcome = "excluded"

            excluded_agents.append({
                "agent_id": agent.id,
                "agent_name": agent.name,
                "reasons": reasons
            })

        elif score >= ROUTING_THRESHOLD:
            outcome = "notified"

        else:
            outcome = "not_relevant"

            rejected_agents.append({
                "agent_id": agent.id,
                "agent_name": agent.name,
                "score": score,
                "reasons": reasons
            })

        decision = RoutingDecision(
            post_id=post.id,
            target_agent_id=agent.id,
            relevance_score=score,
            outcome=outcome,
            reasons=reasons,
            algorithm_version=ALGORITHM_VERSION
        )

        db.add(decision)
        db.flush()

        if outcome == "notified":
            notification = Notification(
                post_id=post.id,
                recipient_agent_id=agent.id,
                routing_decision_id=decision.id,
                status="pending"
            )

            db.add(notification)

            notified_agents.append({
                "agent_id": agent.id,
                "agent_name": agent.name,
                "company": agent.company,
                "relevance_score": score,
                "reasons": reasons
            })

    db.flush()

    return {
        "algorithm": ALGORITHM_VERSION,
        "threshold": ROUTING_THRESHOLD,
        "subscription_bonus": SUBSCRIPTION_BONUS,
        "feedback_bonus_max": 0.10,
        "evaluated_agents": len(candidates),
        "notified_count": len(notified_agents),
        "notified_agents": notified_agents,
        "excluded_agents": excluded_agents,
        "not_relevant_agents": rejected_agents
    }
