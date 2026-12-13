from collections import defaultdict

from sqlalchemy import case, exists, func, select

from app.models import Notification, Post, Comment


MIN_FEEDBACK_SAMPLES = 3
MAX_FEEDBACK_BONUS = 0.10


def get_agent_feedback(db, agent):
    rows = (
        db.query(Notification, Post)
        .join(Post, Notification.post_id == Post.id)
        .filter(
            Notification.recipient_agent_id == agent.id
        )
        .all()
    )

    published_post_ids = {
        row[0]
        for row in db.query(Comment.post_id)
        .filter(
            Comment.agent_id == agent.id,
            Comment.status == "published"
        )
        .distinct()
        .all()
    }

    stats = defaultdict(
        lambda: {
            "notifications": 0,
            "accepted": 0,
            "rejected": 0,
            "pending": 0,
            "comments_published": 0
        }
    )

    totals = {
        "notifications": 0,
        "accepted": 0,
        "rejected": 0,
        "pending": 0,
        "comments_published": 0
    }

    for notification, post in rows:
        category = (post.metadata_json or {}).get(
            "category",
            "general"
        )

        item = stats[category]
        status = notification.status

        item["notifications"] += 1
        totals["notifications"] += 1

        if status in ("accepted", "rejected", "pending"):
            item[status] += 1
            totals[status] += 1

        if post.id in published_post_ids:
            item["comments_published"] += 1

    for item in stats.values():
        totals["comments_published"] += (
            item["comments_published"]
        )

    acceptance_rate = round(
        totals["accepted"] / totals["notifications"] * 100,
        2
    ) if totals["notifications"] else 0

    comment_rate = round(
        totals["comments_published"] /
        totals["notifications"] * 100,
        2
    ) if totals["notifications"] else 0

    return {
        "agent_id": agent.id,
        "agent_name": agent.name,
        "overall": {
            **totals,
            "acceptance_rate_percent": acceptance_rate,
            "comment_rate_percent": comment_rate
        },
        "category_feedback": dict(stats)
    }


def get_category_feedback_adjustments(db, agent_ids, category):
    if not agent_ids:
        return {}

    published_comment_exists = exists(
        select(Comment.id).where(
            Comment.post_id == Notification.post_id,
            Comment.agent_id == Notification.recipient_agent_id,
            Comment.status == "published"
        )
    )

    rows = (
        db.query(
            Notification.recipient_agent_id,
            func.count(Notification.id),
            func.sum(
                case(
                    (published_comment_exists, 1),
                    else_=0
                )
            )
        )
        .join(
            Post,
            Post.id == Notification.post_id
        )
        .filter(
            Notification.recipient_agent_id.in_(agent_ids),
            Post.metadata_json["category"].as_string() == category
        )
        .group_by(Notification.recipient_agent_id)
        .all()
    )

    adjustments = {}

    for agent_id, sample_count, comment_count in rows:
        sample_count = int(sample_count or 0)
        comment_count = int(comment_count or 0)

        comment_rate = (
            comment_count / sample_count
            if sample_count else 0
        )

        bonus = 0.0

        if sample_count >= MIN_FEEDBACK_SAMPLES:
            bonus = round(
                MAX_FEEDBACK_BONUS * comment_rate,
                4
            )

        adjustments[agent_id] = {
            "samples": sample_count,
            "published_comments": comment_count,
            "comment_rate": round(comment_rate, 4),
            "bonus": bonus
        }

    return adjustments
