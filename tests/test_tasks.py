from models import Task, User
import pytest

from sqlalchemy.exc import IntegrityError

import database

from unittest.mock import patch
from sqlalchemy import text

from security import verify_password

# CREATE
def test_create_task(client):
    response = client.post(
        "/tasks",
        json={
            "title": "Test task",
            "description": "Created by pytest",
            "completed": True,
            "priority": 3
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] is not None
    assert data["title"] == "Test task"
    assert data["description"] == "Created by pytest"
    assert data["completed"] is True
    assert data["priority"] == 3

def test_create_task_without_title(client):
    response = client.post(
        "/tasks",
        json={
            "description": "Task without title",
            "priority": 2
        }
    )

    assert response.status_code == 422

def test_create_task_with_default_values(client):
    response = client.post(
        "/tasks",
        json={
            "title": "Default values test"
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["description"] == ""
    assert data["completed"] is False
    assert data["priority"] == 0

@pytest.mark.parametrize("priority", [-1, 11, "5", 2.5, True])
def test_create_task_with_invalid_priority(client, priority):
    response = client.post(
        "/tasks",
        json={
            "title": "Invalid priority",
            "priority": priority
        }
    )

    assert response.status_code == 422


# READ
def test_get_tasks(client, db_session):
    task_1 = Task(
        title="First task",
        description="First description",
        priority=1
    )

    task_2 = Task(
        title="Second task",
        description="Second description",
        priority=2
    )

    db_session.add_all([task_1, task_2])
    db_session.flush()

    response = client.get("/tasks")

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 2

    titles = {task["title"] for task in data}

    assert titles == {"First task", "Second task"}

def test_get_task_by_id(client, db_session):
    task = Task(
        title="Find me"
    )

    db_session.add(task)
    db_session.flush()

    response = client.get(f"/tasks/{task.id}")

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == task.id
    assert data["title"] == "Find me"


# PUT
def test_update_task(client, db_session):
    task = Task(
        title="Old title",
        description="Old description",
        completed=False,
        priority=1
    )

    db_session.add(task)
    db_session.flush()

    response = client.put(
        f"/tasks/{task.id}",
        json={
            "title": "New title",
            "description": "New description",
            "completed": True,
            "priority": 5
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == task.id
    assert data["title"] == "New title"
    assert data["description"] == "New description"
    assert data["completed"] is True
    assert data["priority"] == 5

def test_update_task_with_missing_field(client, db_session):
    task = Task(
        title="Original title",
        description="Original description",
        completed=False,
        priority=2
    )
    db_session.add(task)
    db_session.flush()

    response = client.put(
        f"/tasks/{task.id}",
        json={"title": "Updated title"}
    )

    assert response.status_code == 422

# PATCH
def test_patch_task(client, db_session):
    task = Task(
        title="Original title",
        description="Original description",
        completed=False,
        priority=2
    )

    db_session.add(task)
    db_session.flush()

    response = client.patch(
        f"/tasks/{task.id}",
        json={"title": "Updated title"}
    )

    assert response.status_code == 200
    assert response.json() == {
        "id": task.id,
        "title": "Updated title",
        "description": "Original description",
        "completed": False,
        "priority": 2
    }

def test_patch_task_with_empty_body(client, db_session):
    task = Task(
        title="Original title",
        description="Original description",
        completed=False,
        priority=2
    )
    db_session.add(task)
    db_session.flush()

    response = client.patch(f"/tasks/{task.id}", json={})

    assert response.status_code == 422
    assert response.json()["detail"] == "No fields provided for update"

# DELETE
def test_delete_task(client, db_session):
    task = Task(
        title="Delete me",
        description="Task for deletion",
        completed=False,
        priority=1
    )

    db_session.add(task)
    db_session.flush()

    task_id = task.id

    response = client.delete(f"/tasks/{task_id}")

    assert response.status_code == 204
    assert response.content == b""

    deleted_task = db_session.get(Task, task_id)

    assert deleted_task is None


# NOT FOUND
@pytest.mark.parametrize(
    ("method", "url", "json_data"),
    [
        ("get", "/tasks/999999", None),
        (
            "put",
            "/tasks/999999",
            {
                "title": "New title",
                "description": "New description",
                "completed": True,
                "priority": 5
            }
        ),
        ("patch", "/tasks/999999", {"completed": True}),
        ("delete", "/tasks/999999", None),
    ]
)
def test_task_not_found(client, method, url, json_data):
    request_method = getattr(client, method)

    if json_data is None:
        response = request_method(url)
    else:
        response = request_method(url, json=json_data)

    assert response.status_code == 404
    assert response.json()["detail"] == "Task not found"


# DATABASE CONSTRAINTS
def test_database_rejects_invalid_priority(db_session):
    task = Task(
        title="Invalid priority",
        priority=11
    )

    db_session.add(task)

    with pytest.raises(IntegrityError):
        db_session.commit()

    db_session.rollback()

def test_database_rejects_null_title(db_session):
    task = Task(title=None)
    db_session.add(task)

    with pytest.raises(IntegrityError):
        db_session.commit()

    db_session.rollback()

def test_user_email_unique_constraint(db_session):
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

# REGISTER
def test_register_user(client, db_session):
    user_data = {
        "email": "test@example.com",
        "password": "MySecret123"
    }

    # First registration
    first_response = client.post("/auth/register", json=user_data)

    assert first_response.status_code == 201
    assert first_response.json() == {"email": "test@example.com"}

    # Verify password was hashed
    db_user = db_session.query(User).filter(
        User.email == user_data["email"]
    ).first()

    assert db_user is not None
    assert verify_password("MySecret123", db_user.hashed_password)
    assert not verify_password("WrongPassword", db_user.hashed_password)

    # Duplicate registration
    second_response = client.post("/auth/register", json=user_data)

    assert second_response.status_code == 409

    users_count = db_session.query(User).filter(
        User.email == user_data["email"]
    ).count()

    assert users_count == 1

def test_register_user_invalid_email(client):
    response = client.post(
        "/auth/register",
        json={
            "email": "not-an-email",
            "password": "ValidPassword123"
        }
    )

    assert response.status_code == 422

@pytest.mark.parametrize("password", ["short", "a" * 129, 12345678, None])
def test_register_user_invalid_password(client, password):
    response = client.post(
        "/auth/register",
        json={
            "email": "test@example.com",
            "password": password
        }
    )

    assert response.status_code == 422

