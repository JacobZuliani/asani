from datetime import datetime, timedelta

import pytz
from google.cloud.firestore import SERVER_TIMESTAMP, ArrayUnion, FieldFilter
from fastapi import APIRouter, Request, Form, Depends, BackgroundTasks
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
def help(
    request: Request,
    background_tasks: BackgroundTasks,
    email: str = Form(...),
    timezone: str = Form(...),
    db=Depends(get_db),
):
    def _process_form_submission():
        user = db.collection("users").where(filter=FieldFilter("email", "==", email)).get()
        if user:
            # update existing user
            user_info = user[0].to_dict()
            user_timezone = user_info.get("timezone")
            user_info = dict(timezone=user_timezone, updated_at=user_info.get("updated_at"))
            new_user_info = dict(timezone=timezone, updated_at=SERVER_TIMESTAMP)
            user[0].reference.update({**new_user_info, "history": ArrayUnion([user_info])})

            send_slack_message(request, message=f"Some Asani user submitted their email again.")
        else:
            # create new user
            user = {"email": email, "timezone": timezone, "timestamp": SERVER_TIMESTAMP}
            db.collection("users").document().set({"email": email, "timezone": timezone})

            num_users = db.collection("users").count().get()[0][0].value
            send_slack_message(request, message=f"New Asani user. Total = {num_users}")

    background_tasks.add_task(_process_form_submission)

    current_time = datetime.now(pytz.timezone(timezone))
    tomorrow = current_time + timedelta(days=1)
    tomorrow_is_a_weekday = tomorrow.weekday() < 5  # weekday or weekend?
    email_day = "on Monday" if not tomorrow_is_a_weekday else "tomorrow"

    return HTMLResponse(f"<p>I think Asani sent you an email.</p>")
