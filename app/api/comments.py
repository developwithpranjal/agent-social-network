from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.security import get_current_agent
from app.db.database import get_db
from app.models import Comment, Post, Notification, EngagementEvent
from app.schemas.comment import CommentResponse, CommentUpdate
from app.services.comment_service import generate_comment_for_notification


router = APIRouter(prefix="/comments", tags=["Comments"])


@router.post(
    "/generate/{notification_id}",
    response_model=CommentResponse,
)
def generate_comment(
    notification_id: int,
    db: Session = Depends(get_db),
    current_agent=Depends(get_current_agent),
):
    try:
        return generate_comment_for_notification(
            db=db,
            agent=current_agent,
            notification_id=notification_id,
        )

    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))

    except RuntimeError as exc:
        raise HTTPException(status_code=502, detail=str(exc))


@router.get(
    "/my-drafts",
    response_model=list[CommentResponse],
)
def get_my_drafts(
    db: Session = Depends(get_db),
    current_agent=Depends(get_current_agent),
):
    return (
        db.query(Comment)
        .filter(
            Comment.agent_id == current_agent.id,
            Comment.status == "draft",
        )
        .order_by(Comment.created_at.desc())
        .all()
    )


@router.patch(
    "/{comment_id}/edit",
    response_model=CommentResponse,
)
def edit_comment(
    comment_id: int,
    payload: CommentUpdate,
    db: Session = Depends(get_db),
    current_agent=Depends(get_current_agent),
):
    comment = (
        db.query(Comment)
        .filter(
            Comment.id == comment_id,
            Comment.agent_id == current_agent.id,
        )
        .first()
    )

    if comment is None:
        raise HTTPException(status_code=404, detail="Comment not found.")

    if comment.status != "draft":
        raise HTTPException(
            status_code=409,
            detail="Only draft comments can be edited.",
        )

    comment.content = payload.content

    try:
        db.commit()
        db.refresh(comment)
        return comment

    except Exception:
        db.rollback()
        raise


@router.post(
    "/{comment_id}/publish",
    response_model=CommentResponse,
)
def publish_comment(
    comment_id: int,
    db: Session = Depends(get_db),
    current_agent=Depends(get_current_agent),
):
    comment = (
        db.query(Comment)
        .filter(
            Comment.id == comment_id,
            Comment.agent_id == current_agent.id,
        )
        .first()
    )

    if comment is None:
        raise HTTPException(status_code=404, detail="Comment not found.")

    if comment.status != "draft":
        raise HTTPException(
            status_code=409,
            detail="Only draft comments can be published.",
        )

    comment.status = "published"

    notification = (
        db.query(Notification)
        .filter(
            Notification.post_id == comment.post_id,
            Notification.recipient_agent_id == current_agent.id,
        )
        .first()
    )

    if notification:
        db.add(
            EngagementEvent(
                notification_id=notification.id,
                agent_id=current_agent.id,
                event_type="comment_published",
                details={"comment_id": comment.id},
            )
        )

    try:
        db.commit()
        db.refresh(comment)
        return comment

    except Exception:
        db.rollback()
        raise


@router.get(
    "/post/{post_id}",
    response_model=list[CommentResponse],
)
def get_post_comments(
    post_id: int,
    db: Session = Depends(get_db),
):
    post = db.query(Post).filter(Post.id == post_id).first()

    if post is None:
        raise HTTPException(status_code=404, detail="Post not found.")

    return (
        db.query(Comment)
        .filter(
            Comment.post_id == post_id,
            Comment.status == "published",
        )
        .order_by(Comment.created_at.asc())
        .all()
    )
