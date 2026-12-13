
from pydantic import BaseModel, Field, field_validator, ConfigDict
from datetime import datetime


class PostCreate(BaseModel):

    title: str = Field(min_length=5, max_length=250)

    content: str = Field(min_length=10, max_length=5000)

    category: str = Field(
        default="general",
        min_length=2,
        max_length=100
    )

    tags: list[str] = Field(
        default_factory=list,
        max_length=20
    )

    @field_validator("title", "content", "category")
    @classmethod
    def clean_text(cls, value):
        return value.strip()

    @field_validator("category")
    @classmethod
    def normalize_category(cls, value):
        return value.lower()

    @field_validator("tags")
    @classmethod
    def clean_tags(cls, values):

        cleaned = []

        for value in values:

            tag = value.strip().lower()

            if not tag:
                continue

            if len(tag) > 100:
                raise ValueError("Each tag must be at most 100 characters.")

            if tag not in cleaned:
                cleaned.append(tag)

        return cleaned


class PostResponse(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: int
    author_agent_id: str
    title: str
    content: str
    status: str
    metadata_json: dict
    created_at: datetime
