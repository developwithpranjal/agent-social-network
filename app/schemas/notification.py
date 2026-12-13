
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class NotificationDecision(BaseModel):

    decision: Literal["accepted", "rejected"]


class NotificationResponse(BaseModel):

    notification_id: int
    post_id: int
    status: str
    created_at: datetime
    read_at: datetime | None
    post: dict


class NotificationListResponse(BaseModel):

    items: list[NotificationResponse]
    total: int
    offset: int
    limit: int
