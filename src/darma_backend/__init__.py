import pytz
from google.cloud import firestore, logging
from fastapi import FastAPI, Depends, Request, HTTPException
from fastapi.templating import Jinja2Templates
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException


TZ = pytz.timezone("America/New_York")
PROJECT_ID = "darma-prod"  # if os.environ.get("IN_PRODUCTION") == "True" else "darma-test"

# reduces number of instances / saves across some requests as opposed to using Depends
GCL_CLIENT = logging.Client().logger("darma_backend")

from darma_backend.helpers import Logger


def get_db():
    return firestore.Client(project=PROJECT_ID)


def log_uncaught_exceptions(request: Request):
    """fastapi dependencies cannot be used in `@app.exception_handler`s, this is a workaround."""
    logger = Logger(request=request, gcl_client=GCL_CLIENT, can_tell_slack=False)
    try:
        yield
    except Exception as e:
        if not isinstance(e, StarletteHTTPException):
            print("\n\n\nHERE!!!!!!!!!!!!!!!!\n\n\n\n")
            logger.log_exception(e, tell_slack=True)
        raise e


from darma_backend.endpoints.website import router as website_router


application = FastAPI(docs_url=None, redoc_url=None)
application.mount("/static", StaticFiles(directory="src/darma_backend/static"), name="static")
application.include_router(website_router, dependencies=[Depends(log_uncaught_exceptions)])
templates = Jinja2Templates(directory="src/darma_backend/templates")


@application.get("/favicon.ico")
async def get_favicon():
    return FileResponse("src/darma_backend/static/darma_side.png", media_type="image/png")


@application.get("/privacy")
def home(request: Request):
    return templates.TemplateResponse("privacy.html", {"request": request})
