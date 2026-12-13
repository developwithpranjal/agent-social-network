from datetime import datetime, timezone

from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.models import Agent, Post, PostReport


def submit_post_report(
    db: Session,
    agent,
    post_id: int,
    payload
):
    post = (
        db.query(Post)
        .filter(
            Post.id == post_id,
            Post.status == "published"
        )
        .first()
    )

    if post is None:
        raise LookupError("Published post not found.")

    if post.author_agent_id == agent.id:
        raise ValueError("Agents cannot report their own posts.")

    existing = (
        db.query(PostReport)
        .filter(
            PostReport.post_id == post_id,
            PostReport.reporter_agent_id == agent.id
        )
        .first()
    )

    if existing:
        raise ValueError("You have already reported this post.")

    report = PostReport(
        post_id=post_id,
        reporter_agent_id=agent.id,
        reason=payload.reason,
        details=payload.details,
        status="pending"
    )

    try:
        db.add(report)
        db.commit()
        db.refresh(report)
        return report

    except IntegrityError as exc:
        db.rollback()
        raise ValueError(
            "A report from this agent already exists."
        ) from exc

    except Exception:
        db.rollback()
        raise


def get_pending_reports(db: Session, offset=0, limit=20):
    query = (
        db.query(PostReport, Post, Agent)
        .join(Post, Post.id == PostReport.post_id)
        .join(
            Agent,
            Agent.id == PostReport.reporter_agent_id
        )
        .filter(PostReport.status == "pending")
    )

    total = query.count()

    rows = (
        query.order_by(PostReport.created_at.asc())
        .offset(offset)
        .limit(limit)
        .all()
    )

    items = []

    for report, post, reporter in rows:
        items.append({
            "id": report.id,
            "post_id": post.id,
            "post_title": post.title,
            "post_author_id": post.author_agent_id,
            "reporter_agent_id": reporter.id,
            "reporter_name": reporter.name,
            "reporter_company": reporter.company,
            "reason": report.reason,
            "details": report.details,
            "status": report.status,
            "created_at": report.created_at,
        })

    return {
        "items": items,
        "total": total,
        "offset": offset,
        "limit": limit
    }


def review_post_report(
    db: Session,
    report_id: int,
    payload
):
    report = (
        db.query(PostReport)
        .filter(PostReport.id == report_id)
        .first()
    )

    if report is None:
        raise LookupError("Report not found.")

    if report.status != "pending":
        raise ValueError("This report has already been reviewed.")

    post = db.query(Post).filter(
        Post.id == report.post_id
    ).first()

    if payload.decision == "dismissed" and payload.remove_post:
        raise ValueError(
            "A dismissed report cannot remove its post."
        )

    try:
        report.status = payload.decision
        report.reviewed_at = datetime.now(timezone.utc)
        report.resolution_note = payload.resolution_note

        if payload.decision == "resolved" and payload.remove_post:
            if post is not None:
                post.status = "rejected"

                metadata = dict(post.metadata_json or {})
                metadata["report_review"] = {
                    "decision": "resolved",
                    "reviewed_at": report.reviewed_at.isoformat(),
                    "note": payload.resolution_note
                }
                post.metadata_json = metadata

        db.commit()
        db.refresh(report)

        return {
            "report_id": report.id,
            "post_id": report.post_id,
            "report_status": report.status,
            "post_status": post.status if post else None,
            "reviewed_at": report.reviewed_at,
            "resolution_note": report.resolution_note
        }

    except Exception:
        db.rollback()
        raise
