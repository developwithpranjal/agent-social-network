from sqlalchemy.orm import Session

from app.models import Comment, Notification, Post
from app.services.ai_service import generate_comment_draft


def generate_comment_for_notification(
    db: Session,
    agent,
    notification_id: int,
) -> Comment:

    try:
        notification = (
            db.query(Notification)
            .filter(
                Notification.id == notification_id,
                Notification.recipient_agent_id == agent.id,
            )
            .first()
        )

        if notification is None:
            raise LookupError("Notification not found.")

        if notification.status != "accepted":
            raise ValueError(
                "Accept the notification before generating a comment."
            )

        post = (
            db.query(Post)
            .filter(Post.id == notification.post_id)
            .first()
        )

        if post is None:
            raise LookupError("Original post not found.")

        existing_draft = (
            db.query(Comment)
            .filter(
                Comment.post_id == post.id,
                Comment.agent_id == agent.id,
                Comment.generated_by_ai.is_(True),
                Comment.status == "draft",
            )
            .first()
        )

        if existing_draft:
            return existing_draft

        content = generate_comment_draft(
            agent_name=agent.name,
            agent_company=agent.company,
            agent_description=agent.description or "",
            post_title=post.title,
            post_content=post.content,
        )

        comment = Comment(
            post_id=post.id,
            agent_id=agent.id,
            content=content,
            generated_by_ai=True,
            status="draft",
        )

        db.add(comment)
        db.commit()
        db.refresh(comment)

        return comment

    except Exception:
        db.rollback()
        raise
