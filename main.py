import logging
from typing import Literal

from fastapi import FastAPI, Depends, HTTPException
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session

from database import get_db
from dependencies import get_current_user
from exceptions import integrity_error_handler, operational_error_handler, unhandled_exception_handler
from models import Task, User
from logging_config import setup_logging
from security import create_access_token, hash_password, verify_password


#LOGGING

setup_logging()
logger = logging.getLogger(__name__)


# APPLICATION

app = FastAPI()

app.add_exception_handler(IntegrityError, integrity_error_handler)
app.add_exception_handler(OperationalError, operational_error_handler)
app.add_exception_handler(Exception, unhandled_exception_handler)


# PYDANTIC SCHEMAS

# USER SCHEMAS
class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(strict=True, min_length=8, max_length=128)

class UserLogin(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1,  max_length=128, strict=True)

class UserResponse(BaseModel):
    email: EmailStr


class TokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"

# TASK SCHEMAS
class TaskCreate(BaseModel):
    title: str
    description: str = ""
    completed: bool = False
    priority: int = Field(default=0, strict=True, ge=0, le=10)

class TaskUpdate(BaseModel):
    title: str
    description: str
    completed: bool
    priority: int = Field(strict=True, ge=0, le=10)

class TaskPatch(BaseModel):
    title: str = Field(default=None, strict=True)
    description: str = Field(default=None, strict=True)
    completed: bool = Field(default=None, strict=True)
    priority: int = Field(default=None, strict=True, ge=0, le=10)

class TaskResponse(BaseModel):
    id: int
    title: str
    description: str
    completed: bool
    priority: int

    model_config = {
        "from_attributes": True
    }


# ROOT

@app.get("/")
def root():
    return {"message": "Task Management API is running"}


# TASK ENDPOINTS

# READ
@app.get("/tasks", response_model=list[TaskResponse])
def get_tasks(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(Task).filter(Task.user_id == current_user.id).all()

# READ
@app.get("/tasks/{task_id}", response_model=TaskResponse)
def get_task(task_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    task = db.get(Task, task_id)

    if task is None or task.user_id != current_user.id:
        raise HTTPException(
            status_code=404,
            detail="Task not found"
        )

    return task

# CREATE
@app.post("/tasks", response_model=TaskResponse)
def create_task(task: TaskCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    new_task = Task(
        title=task.title,
        description=task.description,
        completed=task.completed,
        priority=task.priority,
        user_id=current_user.id
    )

    db.add(new_task)
    db.commit()
    db.refresh(new_task)

    return new_task

# UPDATE
@app.put("/tasks/{task_id}", response_model=TaskResponse)
def update_task(task_id: int, task_update: TaskUpdate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    task = db.get(Task, task_id)

    if task is None or task.user_id != current_user.id:
        raise HTTPException(
            status_code=404,
            detail="Task not found"
        )

    task.title = task_update.title
    task.description = task_update.description
    task.completed = task_update.completed
    task.priority = task_update.priority

    db.commit()
    db.refresh(task)

    return task

# PATCH
@app.patch("/tasks/{task_id}", response_model=TaskResponse)
def patch_task(task_id: int, task_update: TaskPatch, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    task = db.get(Task, task_id)

    if task is None or task.user_id != current_user.id:
        raise HTTPException(
            status_code=404,
            detail="Task not found"
        )

    update_data = task_update.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(
            status_code=422,
            detail="No fields provided for update"
        )

    for field, value in update_data.items():
        setattr(task, field, value)

    db.commit()
    db.refresh(task)

    return task

# DELETE
@app.delete("/tasks/{task_id}", status_code=204)
def delete_task(task_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    task = db.get(Task, task_id)

    if task is None or task.user_id != current_user.id:
        raise HTTPException(
            status_code=404,
            detail="Task not found"
        )

    db.delete(task)
    db.commit()


# AUTHENTICATION ENDPOINTS

# REGISTER
@app.post("/auth/register", response_model=UserResponse, status_code=201)
def register_user(user_data: UserCreate, db: Session = Depends(get_db)):
    existing_user = db.query(User).filter(User.email == user_data.email).first()

    if existing_user:
        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )

    hashed_password = hash_password(user_data.password)
    db_user = User(
        email=user_data.email,
        hashed_password=hashed_password
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)

    logger.info("User registered: id=%s", db_user.id)

    return db_user

# LOGIN
@app.post("/auth/login", response_model=TokenResponse)
def login_user(user_data: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(
        User.email == user_data.email
    ).first()

    if not user or not verify_password(
        user_data.password,
        user.hashed_password
    ):
        logger.warning("Authentication failed")
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    access_token = create_access_token(user.id)

    logger.info("User authenticated: id=%s", user.id)

    return {"access_token": access_token}
