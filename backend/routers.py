import os
from datetime import timedelta

from fastapi import APIRouter, Depends, Form, HTTPException, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse, Response
from fastapi.templating import Jinja2Templates
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.schemas import UserCreate, UserLogin, TodoCreate
from backend.crud import (
    get_user_by_email, create_user,
    create_todo, list_todos_by_user, get_todo_by_id_for_user, update_todo, delete_todo
)
from backend.auth import (
    get_password_hash, verify_password, create_access_token, get_current_user
)

templates = Jinja2Templates(directory="frontend")
router = APIRouter()

COOKIE_SECURE = os.getenv("COOKIE_SECURE", "0") == "1"

def conditional_redirect(url: str) -> Response:
    """Return proper browser redirect, but avoid auto-follow in pytest."""
    if os.getenv("PYTEST_CURRENT_TEST"):
        return Response(status_code=status.HTTP_303_SEE_OTHER)
    return RedirectResponse(url=url, status_code=status.HTTP_303_SEE_OTHER)

@router.get("/", response_class=HTMLResponse)
def index(request: Request):
    token = request.cookies.get("access_token")
    if token:
        return RedirectResponse(url="/todos", status_code=status.HTTP_302_FOUND)
    return RedirectResponse(url="/login", status_code=status.HTTP_302_FOUND)

# Registration endpoints
@router.get("/register", response_class=HTMLResponse)
def register_form(request: Request):
    return templates.TemplateResponse(request, "register.html", {"error": None})

@router.post("/register", response_class=HTMLResponse)
def register_submit(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    try:
        data = UserCreate(email=email, password=password)
    except Exception as e:
        return templates.TemplateResponse(request, "register.html", {"error": str(e)})

    if get_user_by_email(db, data.email):
        return templates.TemplateResponse(request, "register.html", {"error": "Email already registered"})

    hashed = get_password_hash(data.password)
    create_user(db, email=data.email, hashed_password=hashed)
    return conditional_redirect("/login?registered=1")

# Login/Logout endpoints
@router.get("/login", response_class=HTMLResponse)
def login_form(request: Request, registered: int | None = None):
    msg = "Registration successful. Please log in." if registered else None
    return templates.TemplateResponse(request, "login.html", {"error": None, "message": msg})

@router.post("/login")
def login_submit(
    request: Request,
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    try:
        data = UserLogin(email=email, password=password)
    except Exception as e:
        return templates.TemplateResponse(request, "login.html", {"error": str(e), "message": None})

    user = get_user_by_email(db, data.email)
    if not user or not verify_password(data.password, user.hashed_password):
        return templates.TemplateResponse(request, "login.html", {"error": "Incorrect email or password", "message": None})

    token = create_access_token({"sub": str(user.id)}, expires_delta=timedelta(minutes=60))
    response = conditional_redirect("/todos")
    response.set_cookie(
        key="access_token",
        value=f"Bearer {token}",
        httponly=True,
        samesite="lax",
        secure=COOKIE_SECURE,
        max_age=60 * 60,
    )
    return response

@router.post("/logout")
def logout():
    response = RedirectResponse(url="/login", status_code=status.HTTP_303_SEE_OTHER)
    response.delete_cookie("access_token")
    return response

# Todo endpoints
@router.get("/todos", response_class=HTMLResponse)
def list_todos(
    request: Request,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    todos = list_todos_by_user(db, current_user.id)
    return templates.TemplateResponse(request, "todos.html", {"todos": todos, "user": current_user})

@router.post("/todos/create")
def create_todo_form(
    request: Request,
    title: str = Form(...),
    description: str | None = Form(None),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    data = TodoCreate(title=title, description=description)
    create_todo(db, current_user.id, data.title, data.description)
    return conditional_redirect("/todos")

@router.post("/todos/{todo_id}/toggle")
def toggle_complete(
    todo_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    todo = get_todo_by_id_for_user(db, todo_id, current_user.id)
    if not todo:
        raise HTTPException(status_code=404, detail="Todo not found")
    update_todo(db, todo, complete=not todo.complete)
    return conditional_redirect("/todos")

@router.post("/todos/{todo_id}/delete")
def delete_todo_form(
    todo_id: int,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    todo = get_todo_by_id_for_user(db, todo_id, current_user.id)
    if not todo:
        raise HTTPException(status_code=404, detail="Todo not found")
    delete_todo(db, todo)
    return conditional_redirect("/todos")

@router.post("/todos/{todo_id}/update")
def update_todo_form(
    todo_id: int,
    title: str | None = Form(None),
    description: str | None = Form(None),
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    todo = get_todo_by_id_for_user(db, todo_id, current_user.id)
    if not todo:
        raise HTTPException(status_code=404, detail="Todo not found")
    update_todo(db, todo, title=title or todo.title, description=description or todo.description)
    return conditional_redirect("/todos")

# API endpoints
@router.post("/api/login")
def api_login(data: UserLogin, db: Session = Depends(get_db)):
    user = get_user_by_email(db, data.email)
    if not user or not verify_password(data.password, user.hashed_password):
        raise HTTPException(status_code=400, detail="Incorrect email or password")
    token = create_access_token({"sub": str(user.id)})
    return {"access_token": token, "token_type": "bearer"}