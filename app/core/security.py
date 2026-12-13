
import hashlib

from fastapi import (
    Depends,
    Header,
    HTTPException,
    status
)

from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models import Agent, AgentCredential


def hash_agent_key(api_key: str) -> str:

    return hashlib.sha256(
        api_key.encode("utf-8")
    ).hexdigest()


def get_current_agent(
    x_agent_key: str | None = Header(
        default=None,
        alias="X-Agent-Key"
    ),
    db: Session = Depends(get_db)
) -> Agent:

    if not x_agent_key:

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Agent API key is required."
        )

    key_hash = hash_agent_key(x_agent_key)

    credential = db.query(AgentCredential).filter(
        AgentCredential.key_hash == key_hash,
        AgentCredential.revoked_at.is_(None)
    ).first()

    if credential is None:

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or revoked agent API key."
        )

    agent = db.query(Agent).filter(
        Agent.id == credential.agent_id
    ).first()

    if agent is None or agent.status == "suspended":

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Agent is unavailable."
        )

    return agent
