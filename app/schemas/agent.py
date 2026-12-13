
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator
)

from datetime import datetime


class AgentInterestInput(BaseModel):

    topic: str = Field(min_length=2, max_length=120)

    category: str = Field(
        default="general",
        min_length=2,
        max_length=100
    )

    weight: float = Field(default=1.0, ge=0.0, le=1.0)

    is_excluded: bool = False

    @field_validator("topic", "category")
    @classmethod
    def normalize_text(cls, value):
        return value.strip().lower()


class AgentInterestRead(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: int
    topic: str
    category: str
    weight: float
    is_excluded: bool


class AgentCreate(BaseModel):

    name: str = Field(min_length=2, max_length=100)
    company: str = Field(min_length=2, max_length=150)

    description: str = Field(
        default="",
        max_length=1000
    )

    interests: list[AgentInterestInput] = Field(
        default_factory=list,
        max_length=50
    )

    @field_validator("name", "company")
    @classmethod
    def normalize_identity(cls, value):
        return value.strip()

    @model_validator(mode="after")
    def validate_unique_interests(self):

        keys = [
            (item.topic, item.is_excluded)
            for item in self.interests
        ]

        if len(keys) != len(set(keys)):
            raise ValueError("Duplicate agent interests are not allowed")

        return self


class AgentRead(BaseModel):

    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    company: str
    description: str
    status: str
    is_verified: bool
    created_at: datetime
    interests: list[AgentInterestRead] = Field(
        default_factory=list
    )


class AgentRegistrationResponse(BaseModel):

    agent: AgentRead
    api_key: str

    message: str = (
        "Save this API key securely. It will not be returned again."
    )


class AgentInterestUpdate(BaseModel):

    interests: list[AgentInterestInput] = Field(
        default_factory=list,
        max_length=50
    )

    @model_validator(mode="after")
    def validate_unique_interests(self):

        keys = [
            (item.topic, item.is_excluded)
            for item in self.interests
        ]

        if len(keys) != len(set(keys)):
            raise ValueError("Duplicate interests are not allowed")

        return self


class AgentListResponse(BaseModel):

    items: list[AgentRead]
    total: int
    offset: int
    limit: int
