import os
import sys
import traceback
from time import time
from uuid import uuid4

import pytz
from google.cloud import firestore, logging
from fastapi import FastAPI, Request, BackgroundTasks
from fastapi.templating import Jinja2Templates
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles


TZ = pytz.timezone("America/New_York")
PROJECT_ID = "asani-help-prod" if os.environ.get("IN_PRODUCTION") == "True" else "asani-help-test"

# reduces number of instances / saves across some requests as opposed to using Depends
GCL_CLIENT = logging.Client().logger("asani_backend")


def get_db():
    return firestore.Client(project=PROJECT_ID)


from asani_backend.helpers import log, send_slack_message
from asani_backend.endpoints.website import router as website_router


application = FastAPI(docs_url=None, redoc_url=None)
application.mount("/static", StaticFiles(directory="src/asani_backend/static"), name="static")
application.include_router(website_router)
templates = Jinja2Templates(directory="src/asani_backend/templates")


@application.get("/favicon.ico")
async def get_favicon():
    return FileResponse("src/asani_backend/static/asani_side.png", media_type="image/png")


@application.get("/privacy")
def home(request: Request):
    return templates.TemplateResponse("privacy.html", {"request": request})


@application.middleware("http")
async def log_and_time_requests_and_errors(request: Request, call_next):
    """
    Fastapi `@app.exception_handler`s:
      - does not allow for use of `Depends`.
      - completely hide errors if middleware is used.
    """
    start = time()
    request.state.uuid = uuid4().hex

    # Important to note that HTTP exceptions do not raise errors here.
    try:
        response = await call_next(request)
    except Exception as e:
        # create new response object to return gracefully.
        response = Response(status_code=500, content="Internal server error.")
        response.background = BackgroundTasks()

        exc_type, exc_value, exc_traceback = sys.exc_info()
        traceback_details = traceback.format_exception(exc_type, exc_value, exc_traceback)
        traceback_str = "".join(traceback_details).split("another exception occurred:")[-1]

        response.background.add_task(log, request, str(e), "ERROR", traceback=traceback_str)
        response.background.add_task(send_slack_message, request, "Asani backend error thrown.")

    response_contains_background_tasks = getattr(response, "background") is not None
    if not response_contains_background_tasks:
        response.background = BackgroundTasks()

    message = f"Received {request.method} at {request.url}"
    response.background.add_task(log, request, message)

    status = response.status_code
    latency = time() - start
    message = f"{request.method} to {request.url} returned {status} after {latency} seconds."
    response.background.add_task(log, request, message, latency=latency)

    return response
