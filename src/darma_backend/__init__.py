import json
from uuid import uuid4
from time import time

import pytz
from google.cloud import firestore, logging
from fastapi import FastAPI, Depends, Request
from starlette.responses import FileResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

TZ = pytz.timezone("America/New_York")
PROJECT_ID = "darma-prod"  # if os.environ.get("IN_PRODUCTION") == "True" else "darma-test"

# reduces number of instances / saves across some requests as opposed to using Depends
GCL_CLIENT = logging.Client().logger("darma_backend")
DB = firestore.Client(project=PROJECT_ID)

from darma_backend.helpers import Logger


def log_uncaught_exceptions(request: Request):
    """fastapi dependencies cannot be used in `@app.exception_handler`s, this is a workaround."""
    logger = Logger(request=request, gcl_client=GCL_CLIENT, can_tell_slack=False)
    try:
        yield
    except Exception as e:
        if not isinstance(e, StarletteHTTPException):
            logger.log_exception(e, tell_slack=True)
        raise e


from darma_backend.endpoints.website import router as website_router


application = FastAPI(docs_url=None, redoc_url=None)
application.include_router(website_router, dependencies=[Depends(log_uncaught_exceptions)])


@application.get("/favicon.ico")
async def get_favicon():
    return FileResponse("src/darma_backend/static/favicon.png", media_type="image/png")


@application.middleware("http")
async def log_and_time_requests(request: Request, call_next):
    start = time()
    request.state.uuid = uuid4().hex
    logger = Logger(request=request, gcl_client=GCL_CLIENT, can_tell_slack=False)
    logger.log(f"Received {request.method} at {request.url}", severity="DEBUG")

    response = await call_next(request)

    status = response.status_code
    msg = f"{request.method} to {request.url} returned {status} after {time()-start} seconds."

    default = lambda o: "<not serializable>"
    loggable_response = json.dumps(vars(response), skipkeys=True, default=default)
    logger.log(msg, response=loggable_response, severity="DEBUG")
    return response
