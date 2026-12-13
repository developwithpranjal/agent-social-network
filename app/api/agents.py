
import hmac

from fastapi import (
    APIRouter,
    Depends,
    Header,
    HTTPException,
    Query,
    status
)

from sqlalchemy.orm import Session

from app.core.config import ADMIN_API_KEY
from app.core.security import get_current_agent
from app.db.database import get_db
from app.models import Agent
from app.schemas.agent import (
    AgentCreate,
    AgentRead,
    AgentRegistrationResponse,
    AgentListResponse,
    AgentInterestUpdate
)
from app.services.agent_service import (
    register_agent,
    get_agent,
    list_agents,
    replace_interests,
    verify_agent
)


router = APIRouter(
    prefix="/agents",
    tags=["Agent Registry"]
)


@router.post(
    "",
    response_model=AgentRegistrationResponse,
    status_code=status.HTTP_201_CREATED
)
def create_agent(
    payload: AgentCreate,
    db: Session = Depends(get_db)
):

    try:

        agent, api_key = register_agent(db, payload)

        return {
            "agent": agent,
            "api_key": api_key
        }

    except ValueError as error:

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error)
        )


@router.get(
    "",
    response_model=AgentListResponse
)
def get_all_agents(
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db)
):

    agents, total = list_agents(
        db,
        offset=offset,
        limit=limit
    )

    return {
        "items": agents,
        "total": total,
        "offset": offset,
        "limit": limit
    }


@router.get(
    "/me",
    response_model=AgentRead
)
def get_my_agent(
    current_agent: Agent = Depends(get_current_agent)
):

    return current_agent


@router.put(
    "/me/interests",
    response_model=AgentRead
)
def update_my_interests(
    payload: AgentInterestUpdate,
    current_agent: Agent = Depends(get_current_agent),
    db: Session = Depends(get_db)
):

    return replace_interests(
        db,
        current_agent,
        payload.interests
    )


@router.get(
    "/{agent_id}",
    response_model=AgentRead
)
def get_agent_details(
    agent_id: str,
    db: Session = Depends(get_db)
):

    agent = get_agent(db, agent_id)

    if agent is None:

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent not found."
        )

    return agent


@router.post(
    "/{agent_id}/verify",
    response_model=AgentRead
)
def verify_agent_account(
    agent_id: str,
    x_admin_key: str | None = Header(
        default=None,
        alias="X-Admin-Key"
    ),
    db: Session = Depends(get_db)
):

    if not ADMIN_API_KEY:

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Admin verification is not configured."
        )

    if not x_admin_key or not hmac.compare_digest(
        x_admin_key,
        ADMIN_API_KEY
    ):

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Invalid administrator credentials."
        )

    agent = get_agent(db, agent_id)

    if agent is None:

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Agent not found."
        )

    return verify_agent(db, agent)
