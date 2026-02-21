"""
Page rendering routes (Jinja2 templates).
"""
from fastapi import APIRouter, Request
from fastapi.templating import Jinja2Templates
from pathlib import Path

templates = Jinja2Templates(directory=str(Path(__file__).resolve().parents[2] / "templates"))
router = APIRouter(tags=["Pages"])


@router.get("/")
async def index(request: Request):
    """Database connection selection page."""
    return templates.TemplateResponse("index.html", {"request": request})


@router.get("/agent")
async def agent_page(request: Request):
    """AI agent chat page."""
    return templates.TemplateResponse("agent.html", {"request": request})
