
<<<<<<< HEAD
# from contextlib import asynccontextmanager

# from fastapi import FastAPI,WebSocket
# from starlette.concurrency import run_in_threadpool

# from app.api.v1.stt import router as stt_router
# from app.api.v1.stt import stt_service
# from app.api.v1.stt_stream import router as stt_stream_router
# # from app.api.v1.stt_stream import stream_stt
# from pathlib import Path
# from fastapi.responses import FileResponse
# from fastapi.staticfiles import StaticFiles


# @asynccontextmanager
# async def lifespan(app: FastAPI):
#     # Load the speech recognition model once at startup
#     await run_in_threadpool(stt_service.load_model)
#     print("STT model initialized successfully.")

#     yield


# app = FastAPI(
#     title="GCM_AGENT",
#     description="AI Voice and Chat Assistant",
#     version="0.1.0",
#     lifespan=lifespan,
# )


# from pathlib import Path
# from fastapi.staticfiles import StaticFiles
# from fastapi.responses import FileResponse

# BASE_DIR = Path(__file__).resolve().parent

# STATIC_DIR = BASE_DIR / "static"
# TEMPLATES_DIR = BASE_DIR / "templates"

# app.mount(
#     "/static",
#     StaticFiles(directory=STATIC_DIR),
#     name="static",
# )
# @asynccontextmanager
# async def lifespan(app: FastAPI):
#     await run_in_threadpool(stt_service.load_model)

#     print("STT model initialized successfully.")

#     yield
# @app.get("/")
# def home():
#     return FileResponse(TEMPLATES_DIR / "index.html")

# @app.get("/health")
# def health_check():
#     return {"status": "healthy"}
# @app.websocket("/ws-test")
# async def websocket_test(websocket: WebSocket):
#     await websocket.accept()
#     await websocket.send_text("WebSocket connected successfully")
#     await websocket.close()


# app.include_router(stt_router, prefix="/api/v1")
# app.include_router(stt_stream_router, prefix="/api/v1")
# # HTTP speech-to-text endpoint

# # Register WebSocket directly on the FastAPI application
# # print("Registering websocket route")
# # app.add_api_websocket_route(
# #     "/api/v1/stt/stream",
# #     stream_stt,
# # )



from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, WebSocket
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool

from app.api.v1.stt import router as stt_router
from app.api.v1.stt import stt_service
from app.api.v1.stt_stream import router as stt_stream_router

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
TEMPLATES_DIR = BASE_DIR / "templates"


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Load the speech recognition model once at startup
    await run_in_threadpool(stt_service.load_model)
    print("STT model initialized successfully.")
    yield

=======
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.api.routes.chat import router as chat_router


BASE_DIR = Path(__file__).resolve().parent
>>>>>>> dd495e365a934f2598bfbcbd8f1d6162e6cc4c25

app = FastAPI(
    title="GCM_AGENT",
    description="AI Voice and Chat Assistant",
    version="0.1.0",
<<<<<<< HEAD
    lifespan=lifespan,
=======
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
>>>>>>> dd495e365a934f2598bfbcbd8f1d6162e6cc4c25
)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/")
<<<<<<< HEAD
def home():
    return FileResponse(TEMPLATES_DIR / "index.html")
=======
def home(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="chat.html",
        context={},
    )
>>>>>>> dd495e365a934f2598bfbcbd8f1d6162e6cc4c25


@app.get("/health")
def health_check():
<<<<<<< HEAD
    return {"status": "healthy"}


@app.websocket("/ws-test")
async def websocket_test(websocket: WebSocket):
    await websocket.accept()
    await websocket.send_text("WebSocket connected successfully")
    await websocket.close()


app.include_router(stt_router, prefix="/api/v1")
app.include_router(stt_stream_router, prefix="/api/v1")
=======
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

    
>>>>>>> dd495e365a934f2598bfbcbd8f1d6162e6cc4c25
