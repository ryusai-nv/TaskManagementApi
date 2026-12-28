import pytest

from sqlalchemy.exc import IntegrityError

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