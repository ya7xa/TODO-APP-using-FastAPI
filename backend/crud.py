from typing import List, Optional
from sqlalchemy.orm import Session

from backend.models import User, Todo

# User CRUD operations
def get_user_by_email(db: Session, email: str) -> Optional[User]:
    return db.query(User).filter(User.email == email).first()

def get_user_by_id(db: Session, user_id: int) -> Optional[User]:
    return db.query(User).filter(User.id == user_id).first()

def create_user(db: Session, email: str, hashed_password: str) -> User:
    user = User(email=email, hashed_password=hashed_password)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

# Todo CRUD operations
def create_todo(db: Session, owner_id: int, title: str, description: Optional[str]) -> Todo:
    todo = Todo(title=title, description=description, owner_id=owner_id)
    db.add(todo)
    db.commit()
    db.refresh(todo)
    return todo

def list_todos_by_user(db: Session, owner_id: int) -> List[Todo]:
    return db.query(Todo).filter(Todo.owner_id == owner_id).order_by(Todo.id.desc()).all()

def get_todo_by_id_for_user(db: Session, todo_id: int, owner_id: int) -> Optional[Todo]:
    return db.query(Todo).filter(Todo.id == todo_id, Todo.owner_id == owner_id).first()

def update_todo(db: Session, todo: Todo, *, title=None, description=None, complete=None) -> Todo:
    if title is not None:
        todo.title = title
    if description is not None:
        todo.description = description
    if complete is not None:
        todo.complete = bool(complete)
    db.commit()
    db.refresh(todo)
    return todo

def delete_todo(db: Session, todo: Todo) -> None:
    db.delete(todo)
    db.commit()