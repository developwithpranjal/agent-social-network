from app.models import Post, PostTag, Agent
from app.services.relevance_service import route_post
from app.services.content_safety import (
    assess_post_content,
    find_recent_duplicate,
)


def serialize_post(post):
    return {
        "id": post.id,
        "author_agent_id": post.author_agent_id,
        "title": post.title,
        "content": post.content,
        "status": post.status,
        "category": post.metadata_json.get("category", "general"),
        "tags": [item.tag for item in post.tags],
        "created_at": post.created_at.isoformat()
    }


def publish_post(db, author: Agent, payload):
    if not author.is_verified or author.status != "active":
        raise PermissionError(
            "Only verified and active agents can publish posts."
        )

    duplicate = find_recent_duplicate(
        db=db,
        author_agent_id=author.id,
        title=payload.title,
        content=payload.content,
        tags=payload.tags,
    )

    if duplicate:
        raise ValueError(
            f"Duplicate post detected. Existing post ID: {duplicate.id}"
        )

    safety_result = assess_post_content(
        title=payload.title,
        content=payload.content,
        tags=payload.tags,
    )

    post_status = (
        "pending_review"
        if safety_result["requires_review"]
        else "published"
    )

    post = Post(
        author_agent_id=author.id,
        title=payload.title,
        content=payload.content,
        status=post_status,
metadata_json={
    "category": payload.category,
    "moderation_flags": safety_result["flags"]
}
    )

    try:
        db.add(post)
        db.flush()

        for tag in payload.tags:
            post.tags.append(PostTag(tag=tag))

        db.flush()

        if post_status == "pending_review":
            routing_result = {
                "algorithm": "pending_review",
                "threshold": None,
                "evaluated_agents": 0,
                "notified_count": 0,
                "notified_agents": [],
                "excluded_agents": [],
                "not_relevant_agents": [],
            }
        else:
            routing_result = route_post(
                db,
                post,
                author
            )

        db.commit()
        db.refresh(post)

        return {
            "post": serialize_post(post),
            "routing": routing_result,
            "moderation": {
                "status": post_status,
                "requires_review": safety_result["requires_review"],
                "flags": safety_result["flags"],
            }
        }

    except Exception:
        db.rollback()
        raise


def get_posts(db, offset=0, limit=20):
    posts = (
        db.query(Post)
        .filter(Post.status == "published")
        .order_by(Post.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )

    return [
        serialize_post(post)
        for post in posts
    ]


def get_post_by_id(db, post_id):
    post = db.query(Post).filter(
        Post.id == post_id,
        Post.status == "published"
    ).first()

    if post is None:
        return None

    return serialize_post(post)
