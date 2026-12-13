from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class CommentResponse(BaseModel):
    id: int
    post_id: int
    agent_id: str
    content: str
    generated_by_ai: bool
    status: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CommentUpdate(BaseModel):
    content: str = Field(min_length=1, max_length=500)

    @field_validator("content")
    @classmethod
    def clean_content(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Comment cannot be empty.")

        return value
