"""FastAPI 入口。"""
from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .api.routes import register
from .services.llm import LLMClient
from .services.skill_index import SkillIndex
from .services.storage import Storage
from .services.triage import TriageService

STATIC_DIR = Path(__file__).parent / "static"


class AppState:
    def __init__(self):
        self.index = SkillIndex()
        self.index.load()
        self.storage = Storage()
        self.llm = LLMClient()
        self.triage = TriageService(self.index, self.storage, self.llm)


app = FastAPI(title="AI 安全运营助手", version="0.1.0")
state = AppState()
app.include_router(register(state))


@app.exception_handler(Exception)
async def unhandled_exception_handler(request, exc):
    """统一兜底：不把堆栈暴露给用户。"""
    return JSONResponse(status_code=500, content={"error": {"code": "INTERNAL", "message": "服务内部错误"}})


@app.get("/")
def index():
    return FileResponse(STATIC_DIR / "index.html")


app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
