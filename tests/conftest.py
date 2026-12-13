import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.main as main_module
from app.db.database import Base
from app.db.database import get_db
from app.api import agents as agents_api
from app.core.rate_limit import reset_rate_limit_state
from app.api import moderation as moderation_api
from app.core import config
from app.api import analytics as analytics_api

@pytest.fixture
def client(monkeypatch):
    reset_rate_limit_state()
    monkeypatch.setattr(
        config,
        "SEMANTIC_ROUTING_ENABLED",
        False,
    )
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    TestingSessionLocal = sessionmaker(
        bind=engine,
        autoflush=False,
        autocommit=False,
        expire_on_commit=False,
    )

    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    main_module.app.dependency_overrides[get_db] = override_get_db

    monkeypatch.setattr(
        main_module,
        "init_db",
        lambda: None,
    )

    monkeypatch.setattr(
        agents_api,
        "ADMIN_API_KEY",
        "test-admin-key",
    )
    monkeypatch.setattr(
    moderation_api,
    "ADMIN_API_KEY",
    "test-admin-key",
    )
    monkeypatch.setattr(
    analytics_api,
    "ADMIN_API_KEY",
    "test-admin-key",
)

    with TestClient(main_module.app) as test_client:
        yield test_client

    main_module.app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()
