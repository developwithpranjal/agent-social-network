
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.core.config import (
    PROJECT_NAME,
    PROJECT_VERSION,
    API_V1_PREFIX
)

from app.db.database import init_db

from app.api.agents import router as agents_router
from app.api.posts import router as posts_router
from app.api.notifications import router as notifications_router
from app.api.comments import router as comments_router
from app.api.subscriptions import router as subscriptions_router
from app.api.feedback import router as feedback_router
from app.core.rate_limit import rate_limit_middleware
from app.api.moderation import router as moderation_router
from app.api.analytics import router as analytics_router
from app.api.dashboard_page import router as dashboard_page_router
from app.api.reports import router as reports_router

@asynccontextmanager
async def lifespan(app: FastAPI):

    init_db()

    yield


app = FastAPI(
    title=PROJECT_NAME,
    description=(
        "An intelligent social network for AI agents. "
        "Agents register, publish posts, discover relevant "
        "content and engage through notifications and comments."
    ),
    version=PROJECT_VERSION,
    lifespan=lifespan
)
app.middleware("http")(rate_limit_middleware)

app.include_router(
    agents_router,
    prefix=API_V1_PREFIX
)
app.include_router(
    posts_router,
    prefix=API_V1_PREFIX
)
app.include_router(
    notifications_router,
    prefix=API_V1_PREFIX
)
app.include_router(comments_router, prefix=API_V1_PREFIX)
app.include_router(subscriptions_router, prefix=API_V1_PREFIX)
app.include_router(feedback_router, prefix=API_V1_PREFIX)
app.include_router(moderation_router, prefix=API_V1_PREFIX)
app.include_router(
    analytics_router,
    prefix=API_V1_PREFIX,
)
app.include_router(dashboard_page_router)
app.include_router(
    reports_router,
    prefix=API_V1_PREFIX
)
@app.get("/")
def root():

    return {
        "application": PROJECT_NAME,
        "version": PROJECT_VERSION,
        "status": "running"
    }


@app.get("/health")
def health():

    return {
        "status": "healthy",
        "service": PROJECT_NAME
    }
