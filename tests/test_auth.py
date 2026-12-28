from models import User, Task


# AUTHENTICATION TESTS

def test_unauthenticated_client_cannot_access_tasks(client):
    response = client.get("/tasks")

    assert response.status_code == 401


# TASK OWNERSHIP TESTS

def test_user_cannot_access_another_users_tasks(authenticated_client, db_session):
    another_user = User(
        email="another@example.com",
        hashed_password="test_hash"
    )
    db_session.add(another_user)
    db_session.commit()
    db_session.refresh(another_user)

    another_task = Task(
        title="Another user's task",
        user_id=another_user.id
    )
    db_session.add(another_task)
    db_session.commit()

    # GET /tasks
    response = authenticated_client.get("/tasks")

    assert response.status_code == 200
    assert response.json() == []

    # GET /tasks/{task_id}
    response = authenticated_client.get(f"/tasks/{another_task.id}")

    assert response.status_code == 404
    assert response.json()["detail"] == "Task not found"

    # PUT /tasks/{task_id}
    response = authenticated_client.put(
        f"/tasks/{another_task.id}",
        json={
            "title": "Hacked title",
            "description": "Hacked description",
            "completed": True,
            "priority": 10
        }
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Task not found"

    db_session.refresh(another_task)
    assert another_task.title == "Another user's task"

    # PATCH /tasks/{task_id}
    response = authenticated_client.patch(
        f"/tasks/{another_task.id}",
        json={"title": "Hacked title"}
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Task not found"

    db_session.refresh(another_task)
    assert another_task.title == "Another user's task"

    # DELETE /tasks/{task_id}
    response = authenticated_client.delete(f"/tasks/{another_task.id}")

    assert response.status_code == 404
    assert response.json()["detail"] == "Task not found"

    assert db_session.get(Task, another_task.id) is not None