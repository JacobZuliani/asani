from datetime import datetime, timedelta

import pytz
from google.cloud.firestore import FieldFilter
from fastapi import APIRouter, Request, Form, Depends
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, FileResponse


from darma_backend import get_db


router = APIRouter()
templates = Jinja2Templates(directory="src/darma_backend/templates")


@router.get("/")
def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@router.post("/help")
def help(email: str = Form(...), timezone: str = Form(...), db=Depends(get_db)):

    # user = db.collection("users").where(FieldFilter("email", "==", email)).get()
    # print(user)
    # print(type(user))
    # if user:
    #     user.update({"timezone": timezone})
    # else:
    #     db.collection("users").document().set({"email": email, "timezone": timezone})

    current_time = datetime.now(pytz.timezone(timezone))
    tomorrow = current_time + timedelta(days=1)
    tomorrow_is_a_weekday = tomorrow.weekday() < 5  # weekday or weekend?
    email_day = "Monday" if not tomorrow_is_a_weekday else "tomorrow"

    return HTMLResponse(f"<p>Darma is Happy.</p>\n<p>Darma will email you {email_day}.</p>")
