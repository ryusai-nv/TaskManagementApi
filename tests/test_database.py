import pytest

from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError,OperationalError

import database
from models import User, Task


# DATABASE CONSTRAINTS

def test_database_rejects_invalid_priority(db_session, test_user):
    task = Task(
        title="Invalid priority",
        priority=11,
        user_id=test_user.id
    )

    db_session.add(task)

    with pytest.raises(IntegrityError):
        db_session.commit()

    db_session.rollback()

def test_database_rejects_null_title(db_session, test_user):
    task = Task(
        title=None, 
        user_id=test_user.id
    )
    db_session.add(task)

    with pytest.raises(IntegrityError):
        db_session.commit()

    db_session.rollback()

def test_database_rejects_duplicate_user_email(db_session):
    user1 = User(
        email="duplicate@example.com",
        hashed_password="hash1"
    )
    db_session.add(user1)
    db_session.commit()

    user2 = User(
        email="duplicate@example.com",
        hashed_password="hash2"
    )
    db_session.add(user2)

    with pytest.raises(IntegrityError):
        db_session.commit()

    db_session.rollback()

def test_database_rejects_invalid_user_id(db_session):
    task = Task(
        title="Invalid user",
        user_id=999999
    )
    db_session.add(task)

    with pytest.raises(IntegrityError):
        db_session.commit()

    db_session.rollback()

def test_database_rejects_deleting_user_with_tasks(db_session, test_user):
    task = Task(
        title="User task",
        user_id=test_user.id
    )
    db_session.add(task)
    db_session.commit()

    db_session.delete(test_user)

    with pytest.raises(IntegrityError):
        db_session.commit()

    db_session.rollback()

def test_database_connection_error():
    engine = create_engine(
        "postgresql+psycopg://taskmanager:wrong@localhost:1/test_db",
        connect_args={"connect_timeout": 1}
    )

    try:
        with pytest.raises(OperationalError):
            with engine.connect():
                pass
    finally:
        engine.dispose()