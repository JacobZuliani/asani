import os
import sys
import traceback
from time import time
from uuid import uuid4

import pytz
from google.cloud import firestore, logging
from fastapi import FastAPI, Depends, Request, BackgroundTasks
from fastapi.templating import Jinja2Templates
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException


TZ = pytz.timezone("America/New_York")
PROJECT_ID = "asani-help-prod" if os.environ.get("IN_PRODUCTION") == "True" else "asani-help-test"

# reduces number of instances / saves across some requests as opposed to using Depends
GCL_CLIENT = logging.Client().logger("asani_backend")

from asani_backend.helpers import log


def get_db():
    return firestore.Client(project=PROJECT_ID)


def log_uncaught_exceptions(request: Request, background_tasks: BackgroundTasks):
    """fastapi dependencies cannot be used in `@app.exception_handler`s, this is a workaround."""
    try:
        yield
    except Exception as e:
        if not isinstance(e, StarletteHTTPException):
            exc_type, exc_value, exc_traceback = sys.exc_info()
            traceback_details = traceback.format_exception(exc_type, exc_value, exc_traceback)
            traceback_str = "".join(traceback_details)

            print("HERE!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!")
            background_tasks.add_task(
                log, request, message=str(e), severity="ERROR", traceback=traceback_str
            )
        raise e


from asani_backend.endpoints.website import router as website_router


application = FastAPI(docs_url=None, redoc_url=None)
application.mount("/static", StaticFiles(directory="src/asani_backend/static"), name="static")
application.include_router(website_router, dependencies=[Depends(log_uncaught_exceptions)])
templates = Jinja2Templates(directory="src/asani_backend/templates")


@application.get("/favicon.ico")
async def get_favicon():
    return FileResponse("src/asani_backend/static/asani_side.png", media_type="image/png")


@application.get("/privacy")
def home(request: Request):
    return templates.TemplateResponse("privacy.html", {"request": request})


@application.middleware("http")
async def log_and_time_requests(request: Request, call_next):
    start = time()
    request.state.uuid = uuid4().hex

    response = await call_next(request)

    response_contains_background_tasks = getattr(response, "background") is not None
    if not response_contains_background_tasks:
        response.background = BackgroundTasks()

    message = f"Received {request.method} at {request.url}"
    response.background.add_task(log, request, message)

    status = response.status_code
    message = f"{request.method} to {request.url} done {status} after {time()-start} seconds."
    response.background.add_task(log, request, message)

    return response
