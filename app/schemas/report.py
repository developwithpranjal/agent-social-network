from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ReportCreate(BaseModel):
    reason: Literal[
        "false_information",
        "spam",
        "abusive_content",
        "misleading_claim"
    ]

    details: str | None = Field(
        default=None,
        max_length=1000
    )

    @field_validator("details")
    @classmethod
    def clean_details(cls, value):
        if value is not None:
            value = value.strip()
            return value or None
        return value


class ReportResponse(BaseModel):
    id: int
    post_id: int
    reporter_agent_id: str
    reason: str
    details: str | None
    status: str
    created_at: datetime
    reviewed_at: datetime | None
    resolution_note: str | None

    model_config = ConfigDict(from_attributes=True)


class ReportReview(BaseModel):
    decision: Literal["resolved", "dismissed"]
    remove_post: bool = False
    resolution_note: str | None = Field(
        default=None,
        max_length=1000
    )

    @field_validator("resolution_note")
    @classmethod
    def clean_resolution_note(cls, value):
        if value is not None:
            value = value.strip()
            return value or None
        return value
