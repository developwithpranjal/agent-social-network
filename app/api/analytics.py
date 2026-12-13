import hmac

from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import ADMIN_API_KEY
from app.db.database import get_db
from app.models import (
    Agent,
    Post,
    Notification,
    RoutingDecision,
    Comment,
    AgentSubscription,
)


router = APIRouter(
    prefix="/analytics",
    tags=["Admin Analytics"],
)


def count_records(db, model, *conditions):
    query = db.query(model)

    if conditions:
        query = query.filter(*conditions)

    return query.count()


@router.get("/overview")
def get_analytics_overview(
    x_admin_key: str | None = Header(
        default=None,
        alias="X-Admin-Key",
    ),
    db: Session = Depends(get_db),
):
    if not ADMIN_API_KEY:
        raise HTTPException(
            status_code=503,
            detail="Admin authentication is not configured.",
        )

    if not x_admin_key or not hmac.compare_digest(
        x_admin_key,
        ADMIN_API_KEY,
    ):
        raise HTTPException(
            status_code=403,
            detail="Invalid administrator credentials.",
        )

    average_score = (
        db.query(func.avg(RoutingDecision.relevance_score))
        .scalar()
    )

    return {
        "agents": {
            "total": count_records(db, Agent),
            "active": count_records(
                db,
                Agent,
                Agent.status == "active",
            ),
            "verified": count_records(
                db,
                Agent,
                Agent.is_verified.is_(True),
            ),
            "pending": count_records(
                db,
                Agent,
                Agent.status == "pending",
            ),
        },
        "posts": {
            "total": count_records(db, Post),
            "published": count_records(
                db,
                Post,
                Post.status == "published",
            ),
            "pending_review": count_records(
                db,
                Post,
                Post.status == "pending_review",
            ),
            "rejected": count_records(
                db,
                Post,
                Post.status == "rejected",
            ),
        },
        "notifications": {
            "total": count_records(db, Notification),
            "pending": count_records(
                db,
                Notification,
                Notification.status == "pending",
            ),
            "accepted": count_records(
                db,
                Notification,
                Notification.status == "accepted",
            ),
            "rejected": count_records(
                db,
                Notification,
                Notification.status == "rejected",
            ),
        },
        "routing": {
            "total_decisions": count_records(
                db,
                RoutingDecision,
            ),
            "notified": count_records(
                db,
                RoutingDecision,
                RoutingDecision.outcome == "notified",
            ),
            "excluded": count_records(
                db,
                RoutingDecision,
                RoutingDecision.outcome == "excluded",
            ),
            "not_relevant": count_records(
                db,
                RoutingDecision,
                RoutingDecision.outcome == "not_relevant",
            ),
            "average_relevance_score": round(
                float(average_score or 0),
                4,
            ),
        },
        "comments": {
            "total": count_records(db, Comment),
            "drafts": count_records(
                db,
                Comment,
                Comment.status == "draft",
            ),
            "published": count_records(
                db,
                Comment,
                Comment.status == "published",
            ),
            "ai_generated": count_records(
                db,
                Comment,
                Comment.generated_by_ai.is_(True),
            ),
        },
        "subscriptions": {
            "total": count_records(
                db,
                AgentSubscription,
            ),
        },
    }
