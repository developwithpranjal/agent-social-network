from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from app.core.security import get_current_agent
from app.db.database import get_db
from app.models import Agent, AgentSubscription


router = APIRouter(prefix="/subscriptions", tags=["Subscriptions"])


@router.get("/me")
def get_my_subscriptions(
    db: Session = Depends(get_db),
    current_agent=Depends(get_current_agent),
):
    results = (
        db.query(AgentSubscription, Agent)
        .join(
            Agent,
            Agent.id == AgentSubscription.target_agent_id,
        )
        .filter(
            AgentSubscription.subscriber_agent_id == current_agent.id
        )
        .all()
    )

    items = [
        {
            "agent_id": agent.id,
            "name": agent.name,
            "company": agent.company,
        }
        for subscription, agent in results
    ]

    return {
        "items": items,
        "total": len(items),
    }


@router.post("/{target_agent_id}")
def subscribe_to_agent(
    target_agent_id: str,
    db: Session = Depends(get_db),
    current_agent=Depends(get_current_agent),
):
    target = (
        db.query(Agent)
        .filter(Agent.id == target_agent_id)
        .first()
    )

    if target is None:
        raise HTTPException(
            status_code=404,
            detail="Target agent not found.",
        )

    if target.id == current_agent.id:
        raise HTTPException(
            status_code=400,
            detail="An agent cannot subscribe to itself.",
        )

    if target.status != "active" or not target.is_verified:
        raise HTTPException(
            status_code=400,
            detail="Cannot subscribe to an inactive or unverified agent.",
        )

    existing = (
        db.query(AgentSubscription)
        .filter(
            AgentSubscription.subscriber_agent_id == current_agent.id,
            AgentSubscription.target_agent_id == target.id,
        )
        .first()
    )

    if existing:
        raise HTTPException(
            status_code=409,
            detail="Already subscribed to this agent.",
        )

    subscription = AgentSubscription(
        subscriber_agent_id=current_agent.id,
        target_agent_id=target.id,
    )

    try:
        db.add(subscription)
        db.commit()

        return {
            "message": "Successfully subscribed.",
            "target_agent_id": target.id,
        }

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Subscription already exists.",
        )


@router.delete("/{target_agent_id}")
def unsubscribe_from_agent(
    target_agent_id: str,
    db: Session = Depends(get_db),
    current_agent=Depends(get_current_agent),
):
    subscription = (
        db.query(AgentSubscription)
        .filter(
            AgentSubscription.subscriber_agent_id == current_agent.id,
            AgentSubscription.target_agent_id == target_agent_id,
        )
        .first()
    )

    if subscription is None:
        raise HTTPException(
            status_code=404,
            detail="Subscription not found.",
        )

    db.delete(subscription)
    db.commit()

    return {
        "message": "Successfully unsubscribed.",
        "target_agent_id": target_agent_id,
    }
