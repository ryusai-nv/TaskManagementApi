
from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session
from sqlalchemy import select

from database import get_db
from models import Task, User

from exceptions import integrity_error_handler
from sqlalchemy.exc import IntegrityError

from security import hash_password

app = FastAPI()

app.add_exception_handler(
    IntegrityError,
    integrity_error_handler
)

class UserCreate(BaseModel):
    email: EmailStr
    password: str = Field(strict=True, min_length=8, max_length=128)

class UserResponse(BaseModel):
    email: EmailStr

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

@app.get("/")
def root():
    return {"message": "Task Management API is running"}

@app.get("/tasks", response_model=list[TaskResponse])
def get_task(db: Session = Depends(get_db)):
    statement = select(Task)

    result = db.scalars(statement).all()

    return result

@app.get("/tasks/{task_id}", response_model=TaskResponse)
def get_task(task_id: int, db: Session = Depends(get_db)):
    task = db.get(Task, task_id)

    if task is None:
        raise HTTPException(
            status_code=404,
            detail="Task not found"
        )

    return task

@app.post("/tasks", response_model=TaskResponse)
def create_task(task: TaskCreate, db: Session = Depends(get_db)):
    new_task = Task(
        title=task.title,
        description=task.description,
        completed=task.completed,
        priority=task.priority
    )

    db.add(new_task)
    db.commit()
    db.refresh(new_task)

    return new_task

@app.put("/tasks/{task_id}", response_model=TaskResponse)
def update_task(task_id: int, task_update: TaskUpdate, db: Session = Depends(get_db)):
    task = db.get(Task, task_id)

    if task is None:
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

@app.patch("/tasks/{task_id}", response_model=TaskResponse)
def patch_task(task_id: int, task_update: TaskPatch, db: Session = Depends(get_db)):
    task = db.get(Task, task_id)

    if task is None:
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

@app.delete("/tasks/{task_id}", status_code=204)
def delete_task(task_id: int, db: Session = Depends(get_db)):
    task = db.query(Task).filter(Task.id == task_id).first()

    if task is None:
        raise HTTPException(
            status_code=404,
            detail="Task not found"
        )

    db.delete(task)
    db.commit()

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

    return db_user
