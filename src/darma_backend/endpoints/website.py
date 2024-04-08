from datetime import datetime, timedelta

import pytz
from google.cloud.firestore import FieldFilter
from fastapi import APIRouter, Request, Form, Depends
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse


from asani_backend import get_db
from asani_backend.helpers import send_slack_message


router = APIRouter()
templates = Jinja2Templates(directory="src/asani_backend/templates")


@router.get("/")
def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@router.post("/help")
def help(request: Request, email: str = Form(...), timezone: str = Form(...), db=Depends(get_db)):

    user = db.collection("users").where(filter=FieldFilter("email", "==", email)).get()

    print("\n\n")
    print("HERE!")
    print(user)
    print(type(user))
    print("\n\n")

    if user:
        user[0].update({"timezone": timezone})

        message = f"User: `{email}` submitted their email again."
        send_slack_message(request, message=f"User: {email} submitted their email again")
    else:
        db.collection("users").document().set({"email": email, "timezone": timezone})

    current_time = datetime.now(pytz.timezone(timezone))
    tomorrow = current_time + timedelta(days=1)
    tomorrow_is_a_weekday = tomorrow.weekday() < 5  # weekday or weekend?
    email_day = "on Monday" if not tomorrow_is_a_weekday else "tomorrow"

    return HTMLResponse(f"<p>Asani is Happy.</p>\n<p>Asani will email you {email_day}.</p>")
