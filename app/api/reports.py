import hmac

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.config import ADMIN_API_KEY
from app.core.security import get_current_agent
from app.db.database import get_db

from app.schemas.report import (
    ReportCreate,
    ReportResponse,
    ReportReview
)

from app.services.report_service import (
    submit_post_report,
    get_pending_reports,
    review_post_report
)


router = APIRouter(
    prefix="/reports",
    tags=["Post Reports"]
)


def verify_report_admin(x_admin_key):
    if not ADMIN_API_KEY:
        raise HTTPException(
            status_code=503,
            detail="Admin authentication is not configured."
        )

    if not x_admin_key or not hmac.compare_digest(
        x_admin_key,
        ADMIN_API_KEY
    ):
        raise HTTPException(
            status_code=403,
            detail="Invalid administrator credentials."
        )


@router.post(
    "/posts/{post_id}",
    response_model=ReportResponse,
    status_code=201
)
def create_post_report(
    post_id: int,
    payload: ReportCreate,
    db: Session = Depends(get_db),
    current_agent=Depends(get_current_agent)
):
    try:
        return submit_post_report(
            db,
            current_agent,
            post_id,
            payload
        )

    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))


@router.get("/pending")
def list_pending_reports(
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    x_admin_key: str | None = Header(
        default=None,
        alias="X-Admin-Key"
    ),
    db: Session = Depends(get_db)
):
    verify_report_admin(x_admin_key)

    return get_pending_reports(db, offset, limit)


@router.post("/admin/{report_id}/review")
def review_report(
    report_id: int,
    payload: ReportReview,
    x_admin_key: str | None = Header(
        default=None,
        alias="X-Admin-Key"
    ),
    db: Session = Depends(get_db)
):
    verify_report_admin(x_admin_key)

    try:
        return review_post_report(
            db,
            report_id,
            payload
        )

    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc))

    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
