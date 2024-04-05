from datetime import datetime, timedelta

import pytz
from fastapi import APIRouter, Request, Form
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, FileResponse


router = APIRouter()
templates = Jinja2Templates(directory="src/darma_backend/templates")


@router.get("/favicon.ico")
async def get_favicon():
    return FileResponse("src/darma_backend/static/favicon.png", media_type="image/png")


@router.get("/")
def home(request: Request):
    context = {"request": request}
    return templates.TemplateResponse("index.html", context)


@router.post("/help")
def help(email: str = Form(...), timezone: str = Form(...)):

    current_time = datetime.now(pytz.timezone(timezone))
    tomorrow = current_time + timedelta(days=1)
    tomorrow_is_a_weekday = tomorrow.weekday() < 5  # weekday or weekend?

    if tomorrow_is_a_weekday:
        return HTMLResponse("<p>Darma is Happy.</p>\n<p>Darma will email you tomorrow.</p>")
    else:
        return HTMLResponse("<p>Darma is Happy.</p>\n<p>Darma will email you on Monday.</p>")
