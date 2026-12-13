import hmac

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.config import ADMIN_API_KEY
from app.db.database import get_db
from app.models import Post, Agent
from app.services.post_service import serialize_post
from app.services.relevance_service import route_post


router = APIRouter(
    prefix="/moderation",
    tags=["Content Moderation"]
)


def verify_admin(x_admin_key):
    if not ADMIN_API_KEY:
        raise HTTPException(
            status_code=503,
            detail="Admin verification is not configured."
        )

    if not x_admin_key or not hmac.compare_digest(
        x_admin_key,
        ADMIN_API_KEY
    ):
        raise HTTPException(
            status_code=403,
            detail="Invalid administrator credentials."
        )


@router.get("/posts/pending")
def get_pending_posts(
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    x_admin_key: str | None = Header(default=None, alias="X-Admin-Key"),
    db: Session = Depends(get_db),
):
    verify_admin(x_admin_key)

    query = db.query(Post).filter(
        Post.status == "pending_review"
    )

    total = query.count()

    posts = (
        query.order_by(Post.created_at.asc())
        .offset(offset)
        .limit(limit)
        .all()
    )

    items = []

    for post in posts:
        items.append({
            **serialize_post(post),
            "author_name": post.author.name,
            "company": post.author.company,
            "moderation_flags": (
                post.metadata_json or {}
            ).get("moderation_flags", [])
        })

    return {
        "items": items,
        "total": total,
        "offset": offset,
        "limit": limit
    }


@router.post("/posts/{post_id}/approve")
def approve_post(
    post_id: int,
    x_admin_key: str | None = Header(default=None, alias="X-Admin-Key"),
    db: Session = Depends(get_db),
):
    verify_admin(x_admin_key)

    post = db.query(Post).filter(
        Post.id == post_id,
        Post.status == "pending_review"
    ).first()

    if post is None:
        raise HTTPException(
            status_code=404,
            detail="Pending post not found."
        )

    author = db.query(Agent).filter(
        Agent.id == post.author_agent_id,
        Agent.status == "active",
        Agent.is_verified.is_(True)
    ).first()

    if author is None:
        raise HTTPException(
            status_code=409,
            detail="Post author is no longer active and verified."
        )

    try:
        post.status = "published"

        metadata = dict(post.metadata_json or {})
        metadata["moderation"] = {
            "decision": "approved",
            "reviewed_at": datetime.now(timezone.utc).isoformat()
        }
        post.metadata_json = metadata

        routing_result = route_post(db, post, author)

        db.commit()
        db.refresh(post)

        return {
            "post": serialize_post(post),
            "moderation": {
                "decision": "approved"
            },
            "routing": routing_result
        }

    except Exception:
        db.rollback()
        raise


@router.post("/posts/{post_id}/reject")
def reject_post(
    post_id: int,
    x_admin_key: str | None = Header(default=None, alias="X-Admin-Key"),
    db: Session = Depends(get_db),
):
    verify_admin(x_admin_key)

    post = db.query(Post).filter(
        Post.id == post_id,
        Post.status == "pending_review"
    ).first()

    if post is None:
        raise HTTPException(
            status_code=404,
            detail="Pending post not found."
        )

    try:
        post.status = "rejected"

        metadata = dict(post.metadata_json or {})
        metadata["moderation"] = {
            "decision": "rejected",
            "reviewed_at": datetime.now(timezone.utc).isoformat()
        }
        post.metadata_json = metadata

        db.commit()

        return {
            "post_id": post.id,
            "status": post.status,
            "moderation": {
                "decision": "rejected"
            }
        }

    except Exception:
        db.rollback()
        raise
