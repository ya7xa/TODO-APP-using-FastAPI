from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.exc import OperationalError
import warnings

from backend.routers import router
from backend.database import Base, engine

#here is the main FastAPI app instance. Setup the app with a title and version
app = FastAPI(title="TODO App (FastAPI)", version="1.0.0")

# Create tables on startup
try:
    Base.metadata.create_all(bind=engine)
except OperationalError as e:
    print(f"Database error: {e}")

# Mount static files (serve from top-level 'static' dir)
app.mount("/static", StaticFiles(directory="static"), name="static")

# Templates directory → HTML files are directly in 'frontend'
templates = Jinja2Templates(directory="frontend")

# Default route → show login page
@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    return templates.TemplateResponse(request, "login.html", {})

# Optional favicon to avoid 404 noise
@app.get("/favicon.png")
async def favicon():
    return FileResponse("static/favicon.png")

# Include your routers
app.include_router(router)
