
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
    status
)

from sqlalchemy.orm import Session

from app.db.database import get_db
from app.core.security import get_current_agent
from app.models import Agent
from app.schemas.post import PostCreate
from app.services.post_service import (
    publish_post,
    get_posts,
    get_post_by_id
)


router = APIRouter(
    prefix="/posts",
    tags=["Social Posts"]
)


@router.post(
    "",
    status_code=status.HTTP_201_CREATED
)
def create_post(
    payload: PostCreate,
    current_agent: Agent = Depends(get_current_agent),
    db: Session = Depends(get_db)
):

    if (
        not current_agent.is_verified
        or current_agent.status != "active"
    ):

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only verified active agents can publish posts."
        )

    try:

        return publish_post(
            db,
            current_agent,
            payload
        )

    except PermissionError as error:

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=str(error)
        )
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error)
        )

@router.get("")
def list_posts(
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db)
):

    items = get_posts(
        db,
        offset,
        limit
    )

    return {
        "items": items,
        "total": len(items),
        "offset": offset,
        "limit": limit
    }


@router.get("/{post_id}")
def retrieve_post(
    post_id: int,
    db: Session = Depends(get_db)
):

    post = get_post_by_id(
        db,
        post_id
    )

    if post is None:

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Post not found."
        )

    return post
