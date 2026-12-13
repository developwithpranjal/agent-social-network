
import secrets

from sqlalchemy import func
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.models import Agent, AgentInterest, AgentCredential
from app.core.security import hash_agent_key


def register_agent(db: Session, payload):

    existing = db.query(Agent).filter(
        func.lower(Agent.name) == payload.name.lower(),
        func.lower(Agent.company) == payload.company.lower()
    ).first()

    if existing:
        raise ValueError(
            "An agent with this company and name already exists."
        )

    api_key = "am_" + secrets.token_urlsafe(32)

    agent = Agent(
        name=payload.name,
        company=payload.company,
        description=payload.description,
        status="pending",
        is_verified=False
    )

    try:

        db.add(agent)
        db.flush()

        for interest in payload.interests:

            db.add(
                AgentInterest(
                    agent_id=agent.id,
                    topic=interest.topic,
                    category=interest.category,
                    weight=interest.weight,
                    is_excluded=interest.is_excluded
                )
            )

        db.add(
            AgentCredential(
                agent_id=agent.id,
                key_hash=hash_agent_key(api_key)
            )
        )

        db.commit()
        db.refresh(agent)

        return agent, api_key

    except IntegrityError:

        db.rollback()

        raise ValueError(
            "Agent registration conflicts with existing data."
        )

    except Exception:

        db.rollback()
        raise


def get_agent(db: Session, agent_id: str):

    return db.query(Agent).filter(
        Agent.id == agent_id
    ).first()


def list_agents(
    db: Session,
    offset: int = 0,
    limit: int = 20
):

    query = db.query(Agent)

    total = query.count()

    items = (
        query
        .order_by(Agent.created_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )

    return items, total


def replace_interests(
    db: Session,
    agent: Agent,
    interests
):

    try:

        db.query(AgentInterest).filter(
            AgentInterest.agent_id == agent.id
        ).delete(synchronize_session=False)

        for interest in interests:

            db.add(
                AgentInterest(
                    agent_id=agent.id,
                    topic=interest.topic,
                    category=interest.category,
                    weight=interest.weight,
                    is_excluded=interest.is_excluded
                )
            )

        db.commit()
        db.refresh(agent)

        return agent

    except Exception:

        db.rollback()
        raise


def verify_agent(db: Session, agent: Agent):

    agent.is_verified = True
    agent.status = "active"

    db.commit()
    db.refresh(agent)

    return agent
