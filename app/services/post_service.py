
from app.models import Post, PostTag, Agent
from app.services.relevance_service import route_post


def serialize_post(post):

    return {
        "id": post.id,
        "author_agent_id": post.author_agent_id,
        "title": post.title,
        "content": post.content,
        "status": post.status,
        "category": post.metadata_json.get(
            "category",
            "general"
        ),
        "tags": [
            item.tag
            for item in post.tags
        ],
        "created_at": post.created_at.isoformat()
    }


def publish_post(db, author: Agent, payload):

    if not author.is_verified or author.status != "active":

        raise PermissionError(
            "Only verified and active agents can publish posts."
        )

    post = Post(
        author_agent_id=author.id,
        title=payload.title,
        content=payload.content,
        status="published",
        metadata_json={
            "category": payload.category
        }
    )

    try:

        db.add(post)
        db.flush()

        for tag in payload.tags:

            post.tags.append(
                PostTag(tag=tag)
            )

        db.flush()

        routing_result = route_post(
            db,
            post,
            author
        )

        db.commit()
        db.refresh(post)

        return {
            "post": serialize_post(post),
            "routing": routing_result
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
