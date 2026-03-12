import os
from datetime import datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

os.environ["ENABLE_REDIS_LISTENER"] = "false"

from app.core.database import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models.service import Service  # noqa: E402

TEST_DB_URL = "sqlite:///./test_deployradar.db"
engine = create_engine(TEST_DB_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="session", autouse=True)
def setup_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def db_session():
    connection = engine.connect()
    transaction = connection.begin()
    session = TestingSessionLocal(bind=connection)

    yield session

    session.close()
    transaction.rollback()
    connection.close()


@pytest.fixture()
def client(db_session):
    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture()
def service_factory(db_session):
    def _create(name: str = "auth-service"):
        service = Service(
            name=name,
            repo_url=f"https://example.com/{name}",
            language="Python/FastAPI",
            team="Platform",
            owner_email="platform@example.com",
            current_version="1.0.0",
            previous_version="0.9.0",
            health_status="healthy",
            health_score=95.0,
            created_at=datetime.utcnow(),
        )
        db_session.add(service)
        db_session.commit()
        db_session.refresh(service)
        return service

    return _create
