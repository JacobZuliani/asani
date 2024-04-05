from fastapi import APIRouter, Request
from fastapi.templating import Jinja2Templates


router = APIRouter()
templates = Jinja2Templates(directory="src/darma_backend/templates")


# @router.get("/")
# def home():

#     html_content = "<html><body><h1>Hello, FastAPI!</h1></body></html>"
#     return HTMLResponse(html_content)


@router.get("/")
def home(request: Request):
    context = {"request": request, "my_variable": "Hello, World!"}
    return templates.TemplateResponse("index.html", context)
