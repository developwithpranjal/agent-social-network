from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.security import get_current_agent
from app.db.database import get_db
from app.services.feedback_service import get_agent_feedback


router = APIRouter(prefix="/feedback", tags=["Feedback"])


@router.get("/me")
def get_my_feedback(
    db: Session = Depends(get_db),
    current_agent=Depends(get_current_agent),
):
    return get_agent_feedback(
        db=db,
        agent=current_agent
    )
