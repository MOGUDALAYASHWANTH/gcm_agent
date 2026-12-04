
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.api.routes.chat import router as chat_router


BASE_DIR = Path(__file__).resolve().parent

app = FastAPI(
    title="GCM_AGENT",
    description="AI Voice and Chat Assistant",
    version="0.1.0",
)

# Static files: CSS, JavaScript, images
app.mount(
    "/static",
    StaticFiles(directory=BASE_DIR / "static"),
    name="static",
)

# HTML templates
templates = Jinja2Templates(
    directory=BASE_DIR / "templates"
)


@app.get("/")
def home(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="chat.html",
        context={},
    )


@app.get("/health")
def health_check():
    return {
        "status": "healthy"
    }


app.include_router(chat_router)



@app.get("/demo")
def bizworldusa_demo(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="bizworldusa_demo.html",
        context={}
    )

    