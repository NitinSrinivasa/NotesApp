import os

os.environ["OPENAI_API_KEY"] = "test-key"

import pytest

from fastapi.testclient import TestClient

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from database import Base
from main import app, get_db
from models import User, Note


engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


def override_get_db():
    db = TestingSessionLocal()

    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)


@pytest.fixture(autouse=True)
def reset_db():
    Base.metadata.create_all(bind=engine)

    yield

    Base.metadata.drop_all(bind=engine)


def test_create_user_api():
    response = client.post(
        "/users/",
        json={
            "username": "nitin",
            "email": "nitinsrinivasa@example.com"
        }
    )

    assert response.status_code == 200
    assert response.json()["username"] == "nitin"
    assert response.json()["email"] == "nitinsrinivasa@example.com"