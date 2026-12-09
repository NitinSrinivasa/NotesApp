import pytest

from fastapi import HTTPException

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from database import Base
from models import User, Note
from schemas import UserCreate, NoteCreate

from crud import (
    create_user,
    create_note,
    get_notes_for_user,
    update_note,
    delete_note,
    get_user_by_username,
)

@pytest.fixture
def db():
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

    print("TABLES:", Base.metadata.tables.keys())

    Base.metadata.create_all(bind=engine)

    session = TestingSessionLocal()

    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)

def test_create_user(db):
    user = UserCreate(username="nitin", email="nitin@example.com")
    result = create_user(db, user)
    assert result['username'] == "nitin"
    assert result['email'] == "nitin@example.com"

def test_duplicate_username(db):
    user = UserCreate(
        username="nitin",
        email="first@example.com"
    )

    create_user(db, user)

    duplicate = UserCreate(
        username="nitin",
        email="second@example.com"
    )

    with pytest.raises(HTTPException) as error:
        create_user(db, duplicate)

    assert error.value.status_code == 400
    assert error.value.detail == "Username already taken"

def test_create_note_for_user(db):
    user = UserCreate(username="nitin", email="nitinsrinivasa@example.com")
    created_user = create_user(db, user)
    note = NoteCreate(title="Test Note", content="This is a test note.")
    created_note = create_note(db,note, user_id=created_user['id'])
    assert created_note['title'] == "Test Note"
    assert created_note['content'] == "This is a test note."

def test_get_notes_for_user(db):
    user = UserCreate(username="nitin", email="nitinsrinivasa@example.com")
    created_user = create_user(db, user)
    note1 = NoteCreate(title="Note 1", content ="Content 1")
    note2 = NoteCreate(title="Note 2", content ="Content 2")
    create_note(db, note1, user_id=created_user['id'])
    create_note(db, note2, user_id=created_user['id'])
    notes = get_notes_for_user(db, user_id=created_user['id'])
    assert len(notes) == 2

def test_create_note_for_missing_user(db):
    note = NoteCreate(title="Test Note", content="This is a test note.")
    with pytest.raises(HTTPException) as error:
        create_note(db, note, user_id=999)
    assert error.value.status_code == 404
    assert error.value.detail == "User not found"

def test_update_note_for_user(db):
    user = UserCreate(username="nitin", email="nitinsrinivasa@example.com")
    created_user = create_user(db, user)
    note = NoteCreate(
        title="Original Title",
        content="Original Content"
    )
    created_note = create_note(
        db,
        note,
        user_id=created_user['id']
    )
    updated_note = update_note(
        db,
        note_id=created_note['id'],
        user_id=created_user['id'],
        updated_data=NoteCreate(
            title="Updated Title",
            content="Updated Content"
        )
    )
    assert updated_note['title'] == "Updated Title"
    assert updated_note['content'] == "Updated Content"
def test_delete_note_for_user(db):
    user = UserCreate(username="nitin", email="nitinsrinivasa@example.com")
    created_user = create_user(db, user)
    note = NoteCreate(title = "Note to Delete", content = "Content to Delete")
    created_note = create_note(db, note, user_id=created_user['id'])
    delete_note(db, note_id=created_note['id'], user_id=created_user['id'])
    notes = get_notes_for_user(db, user_id=created_user['id'])
    assert len(notes) == 0

def test_get_user_by_username(db):
    user = UserCreate(username="nitin", email="nitinsrinivasa@example.com")
    create_user(db, user)
    retrieved_user = get_user_by_username(username="nitin", db=db)
    assert retrieved_user['username'] == "nitin"