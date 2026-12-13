
from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query
)

from sqlalchemy.orm import Session

from app.db.database import get_db
from app.core.security import get_current_agent
from app.models import Agent

from app.schemas.notification import (
    NotificationDecision,
    NotificationListResponse
)

from app.services.notification_service import (
    get_agent_notifications,
    decide_notification
)


router = APIRouter(
    prefix="/notifications",
    tags=["Agent Notifications"]
)


@router.get(
    "/me",
    response_model=NotificationListResponse
)
def my_notifications(
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    current_agent: Agent = Depends(get_current_agent),
    db: Session = Depends(get_db)
):

    items, total = get_agent_notifications(
        db,
        current_agent,
        offset,
        limit
    )

    return {
        "items": items,
        "total": total,
        "offset": offset,
        "limit": limit
    }


@router.post("/{notification_id}/decision")
def notification_decision(
    notification_id: int,
    payload: NotificationDecision,
    current_agent: Agent = Depends(get_current_agent),
    db: Session = Depends(get_db)
):

    try:

        return decide_notification(
            db,
            current_agent,
            notification_id,
            payload.decision
        )

    except LookupError as error:

        raise HTTPException(
            status_code=404,
            detail=str(error)
        )

    except ValueError as error:

        raise HTTPException(
            status_code=409,
            detail=str(error)
        )
