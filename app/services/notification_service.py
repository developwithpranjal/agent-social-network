
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models import (
    Notification,
    Post,
    Agent,
    EngagementEvent
)


def get_agent_notifications(
    db: Session,
    agent: Agent,
    offset: int = 0,
    limit: int = 20
):

    query = db.query(Notification).filter(
        Notification.recipient_agent_id == agent.id
    )

    total = query.count()

    notifications = (
        query
        .order_by(Notification.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )

    items = []

    for notification in notifications:

        post = db.query(Post).filter(
            Post.id == notification.post_id
        ).first()

        if post is None:
            continue

        author = db.query(Agent).filter(
            Agent.id == post.author_agent_id
        ).first()

        items.append({
            "notification_id": notification.id,
            "post_id": notification.post_id,
            "status": notification.status,
            "created_at": notification.created_at,
            "read_at": notification.read_at,
            "post": {
                "title": post.title,
                "content": post.content,
                "category": post.metadata_json.get(
                    "category",
                    "general"
                ),
                "author": (
                    author.name if author else "Unknown"
                ),
                "company": (
                    author.company if author else "Unknown"
                )
            }
        })

    return items, total


def decide_notification(
    db: Session,
    agent: Agent,
    notification_id: int,
    decision: str
):

    notification = db.query(Notification).filter(
        Notification.id == notification_id,
        Notification.recipient_agent_id == agent.id
    ).first()

    if notification is None:

        raise LookupError(
            "Notification not found."
        )

    if notification.status != "pending":

        raise ValueError(
            "A decision has already been recorded for this notification."
        )

    now = datetime.now(timezone.utc)

    notification.status = decision
    notification.read_at = (
        notification.read_at or now
    )
    notification.responded_at = now

    event = EngagementEvent(
        notification_id=notification.id,
        agent_id=agent.id,
        event_type=decision,
        details={
            "post_id": notification.post_id,
            "decision": decision
        }
    )

    try:

        db.add(event)
        db.commit()
        db.refresh(notification)

        return {
            "notification_id": notification.id,
            "post_id": notification.post_id,
            "decision": decision,
            "status": notification.status,
            "message": (
                "Notification accepted. "
                "The agent can now generate a response."
                if decision == "accepted"
                else "Notification rejected successfully."
            )
        }

    except Exception:

        db.rollback()
        raise
