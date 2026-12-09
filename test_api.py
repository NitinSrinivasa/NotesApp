import os

os.environ.setdefault("OPENAI_API_KEY", "test-key")

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import database
import models

test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=test_engine,
)

database.engine = test_engine
database.SessionLocal = TestingSessionLocal

from main import app, get_db

API_HEADERS = {"X-API-Key": "supersecretkey123"}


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
    models.Base.metadata.create_all(bind=test_engine)
    yield
    models.Base.metadata.drop_all(bind=test_engine)


def create_test_user(username="nitin", email="nitinsrinivasa@example.com"):
    response = client.post(
        "/users/",
        json={"username": username, "email": email},
        headers=API_HEADERS,
    )
    assert response.status_code == 200
    return response.json()


def test_create_user_api():
    response = client.post(
        "/users/",
        json={
            "username": "nitin",
            "email": "nitinsrinivasa@example.com",
        },
        headers=API_HEADERS,
    )

    assert response.status_code == 200
    assert response.json()["username"] == "nitin"
    assert response.json()["email"] == "nitinsrinivasa@example.com"


def test_note_api_lifecycle():
    user = create_test_user()
    user_id = user["id"]

    create_response = client.post(
        f"/users/{user_id}/notes/",
        json={"title": "Original Title", "content": "Original Content"},
        headers=API_HEADERS,
    )
    assert create_response.status_code == 200

    created_note = create_response.json()
    note_id = created_note["id"]
    assert created_note["title"] == "Original Title"
    assert created_note["content"] == "Original Content"

    read_response = client.get(
        f"/users/{user_id}/notes/",
        headers=API_HEADERS,
    )
    assert read_response.status_code == 200
    assert len(read_response.json()) == 1

    update_response = client.put(
        f"/users/{user_id}/notes/{note_id}",
        json={"title": "Updated Title", "content": "Updated Content"},
        headers=API_HEADERS,
    )
    assert update_response.status_code == 200
    assert update_response.json()["title"] == "Updated Title"
    assert update_response.json()["content"] == "Updated Content"

    delete_response = client.delete(
        f"/users/{user_id}/notes/{note_id}",
        headers=API_HEADERS,
    )
    assert delete_response.status_code == 200
    assert delete_response.json()["detail"] == "Note deleted successfully"

    final_read = client.get(
        f"/users/{user_id}/notes/",
        headers=API_HEADERS,
    )
    assert final_read.status_code == 200
    assert final_read.json() == []


def test_create_note_for_missing_user_api():
    response = client.post(
        "/users/999/notes/",
        json={"title": "Test Note", "content": "This should fail."},
        headers=API_HEADERS,
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "User not found"


def test_api_rejects_missing_api_key():
    response = client.post(
        "/users/",
        json={
            "username": "nitin",
            "email": "nitinsrinivasa@example.com",
        },
    )

    assert response.status_code == 403
