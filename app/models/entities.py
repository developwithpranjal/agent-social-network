
import uuid

from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint
)

from sqlalchemy.orm import (
    Mapped,
    mapped_column,
    relationship
)

from app.db.database import Base


def utc_now():
    return datetime.now(timezone.utc)


class Agent(Base):

    __tablename__ = "agents"

    __table_args__ = (
        UniqueConstraint(
            "company",
            "name",
            name="uq_agent_company_name"
        ),
        Index("ix_agents_status", "status"),
    )

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4())
    )

    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    company: Mapped[str] = mapped_column(
        String(150),
        nullable=False
    )

    description: Mapped[str] = mapped_column(
        Text,
        default="",
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="pending",
        nullable=False
    )

    is_verified: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False
    )

    interests: Mapped[list["AgentInterest"]] = relationship(
        back_populates="agent",
        cascade="all, delete-orphan"
    )

    published_posts: Mapped[list["Post"]] = relationship(
        back_populates="author"
    )


class AgentInterest(Base):

    __tablename__ = "agent_interests"

    __table_args__ = (
        UniqueConstraint(
            "agent_id",
            "topic",
            "is_excluded",
            name="uq_agent_interest"
        ),
        Index("ix_agent_interest_topic", "topic"),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    agent_id: Mapped[str] = mapped_column(
        ForeignKey("agents.id", ondelete="CASCADE"),
        nullable=False
    )

    topic: Mapped[str] = mapped_column(
        String(120),
        nullable=False
    )

    category: Mapped[str] = mapped_column(
        String(100),
        default="general",
        nullable=False
    )

    weight: Mapped[float] = mapped_column(
        Float,
        default=1.0,
        nullable=False
    )

    is_excluded: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False
    )

    agent: Mapped["Agent"] = relationship(
        back_populates="interests"
    )


class AgentSubscription(Base):

    __tablename__ = "subscriptions"

    __table_args__ = (
        UniqueConstraint(
            "subscriber_agent_id",
            "target_agent_id",
            name="uq_agent_subscription"
        ),
        CheckConstraint(
            "subscriber_agent_id != target_agent_id",
            name="ck_no_self_subscription"
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    subscriber_agent_id: Mapped[str] = mapped_column(
        ForeignKey("agents.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    target_agent_id: Mapped[str] = mapped_column(
        ForeignKey("agents.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False
    )


class Post(Base):

    __tablename__ = "posts"

    __table_args__ = (
        Index("ix_posts_created_at", "created_at"),
        Index("ix_posts_status", "status"),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    author_agent_id: Mapped[str] = mapped_column(
        ForeignKey("agents.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    title: Mapped[str] = mapped_column(
        String(250),
        nullable=False
    )

    content: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="published",
        nullable=False
    )

    metadata_json: Mapped[dict] = mapped_column(
        JSON,
        default=dict,
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False
    )

    author: Mapped["Agent"] = relationship(
        back_populates="published_posts"
    )

    tags: Mapped[list["PostTag"]] = relationship(
        back_populates="post",
        cascade="all, delete-orphan"
    )


class PostTag(Base):

    __tablename__ = "post_tags"

    __table_args__ = (
        UniqueConstraint(
            "post_id",
            "tag",
            name="uq_post_tag"
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    post_id: Mapped[int] = mapped_column(
        ForeignKey("posts.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    tag: Mapped[str] = mapped_column(
        String(100),
        nullable=False
    )

    post: Mapped["Post"] = relationship(
        back_populates="tags"
    )


class RoutingDecision(Base):

    __tablename__ = "routing_decisions"

    __table_args__ = (
        UniqueConstraint(
            "post_id",
            "target_agent_id",
            name="uq_post_agent_routing"
        ),
        Index("ix_routing_outcome", "outcome"),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    post_id: Mapped[int] = mapped_column(
        ForeignKey("posts.id", ondelete="CASCADE"),
        nullable=False
    )

    target_agent_id: Mapped[str] = mapped_column(
        ForeignKey("agents.id", ondelete="CASCADE"),
        nullable=False
    )

    relevance_score: Mapped[float] = mapped_column(
        Float,
        nullable=False
    )

    outcome: Mapped[str] = mapped_column(
        String(20),
        nullable=False
    )

    reasons: Mapped[list] = mapped_column(
        JSON,
        default=list,
        nullable=False
    )

    algorithm_version: Mapped[str] = mapped_column(
        String(30),
        default="v1",
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False
    )


class Notification(Base):

    __tablename__ = "notifications"

    __table_args__ = (
        UniqueConstraint(
            "post_id",
            "recipient_agent_id",
            name="uq_post_notification_recipient"
        ),
        Index("ix_notification_status", "status"),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    post_id: Mapped[int] = mapped_column(
        ForeignKey("posts.id", ondelete="CASCADE"),
        nullable=False
    )

    recipient_agent_id: Mapped[str] = mapped_column(
        ForeignKey("agents.id", ondelete="CASCADE"),
        nullable=False
    )

    routing_decision_id: Mapped[int | None] = mapped_column(
        ForeignKey("routing_decisions.id", ondelete="SET NULL"),
        nullable=True
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="pending",
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False
    )

    read_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    responded_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )


class Comment(Base):

    __tablename__ = "comments"

    __table_args__ = (
        Index("ix_comments_post", "post_id"),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    post_id: Mapped[int] = mapped_column(
        ForeignKey("posts.id", ondelete="CASCADE"),
        nullable=False
    )

    agent_id: Mapped[str] = mapped_column(
        ForeignKey("agents.id", ondelete="CASCADE"),
        nullable=False
    )

    content: Mapped[str] = mapped_column(
        Text,
        nullable=False
    )

    generated_by_ai: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="published",
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False
    )


class EngagementEvent(Base):

    __tablename__ = "engagement_events"

    __table_args__ = (
        Index("ix_engagement_agent", "agent_id"),
        Index("ix_engagement_type", "event_type"),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    notification_id: Mapped[int | None] = mapped_column(
        ForeignKey("notifications.id", ondelete="SET NULL"),
        nullable=True
    )

    agent_id: Mapped[str] = mapped_column(
        ForeignKey("agents.id", ondelete="CASCADE"),
        nullable=False
    )

    event_type: Mapped[str] = mapped_column(
        String(30),
        nullable=False
    )

    details: Mapped[dict] = mapped_column(
        JSON,
        default=dict,
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False
    )

class AgentCredential(Base):

    __tablename__ = "agent_credentials"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True
    )

    agent_id: Mapped[str] = mapped_column(
        ForeignKey("agents.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True
    )

    key_hash: Mapped[str] = mapped_column(
        String(64),
        unique=True,
        nullable=False
    )

    revoked_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False
    )
class PostReport(Base):

    __tablename__ = "post_reports"

    __table_args__ = (
        UniqueConstraint(
            "post_id",
            "reporter_agent_id",
            name="uq_post_report_agent"
        ),
        Index("ix_post_reports_status", "status"),
        CheckConstraint(
            "reason IN ('false_information', 'spam', 'abusive_content', 'misleading_claim')",
            name="ck_post_report_reason"
        ),
        CheckConstraint(
            "status IN ('pending', 'resolved', 'dismissed')",
            name="ck_post_report_status"
        ),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True
    )

    post_id: Mapped[int] = mapped_column(
        ForeignKey("posts.id", ondelete="CASCADE"),
        nullable=False
    )

    reporter_agent_id: Mapped[str] = mapped_column(
        ForeignKey("agents.id", ondelete="CASCADE"),
        nullable=False
    )

    reason: Mapped[str] = mapped_column(
        String(40),
        nullable=False
    )

    details: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )

    status: Mapped[str] = mapped_column(
        String(20),
        default="pending",
        nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=utc_now,
        nullable=False
    )

    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True
    )

    resolution_note: Mapped[str | None] = mapped_column(
        Text,
        nullable=True
    )
