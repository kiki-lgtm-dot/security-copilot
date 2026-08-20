"""API 路由。"""
from fastapi import APIRouter, HTTPException

from ..schemas.models import (
    SkillMatch,
    SkillSearchRequest,
    SkillSearchResponse,
    TriageRequest,
    TriageResult,
)
from ..services.llm import LLMError
from ..services.triage import TriageService

router = APIRouter(prefix="/api/v1")


def register(app_state):
    """把共享服务挂到路由上。app_state 由 main.py 构造。"""
    router.app_state = app_state
    return router


@router.get("/health")
def health():
    return {"status": "ok", "skill_count": router.app_state.index.count()}


@router.post("/skills/search", response_model=SkillSearchResponse)
def search_skills(req: SkillSearchRequest):
    allowed, blocked = router.app_state.index.search(req.query, limit=req.limit)
    results = [
        SkillMatch(
            name=rec.name,
            description=rec.description[:200],
            subdomain=rec.subdomain,
            category=rec.category,
            score=round(score, 2),
            match_reasons=reasons[:3],
        )
        for score, reasons, rec in allowed
    ]
    return SkillSearchResponse(results=results, blocked=blocked)


@router.post("/triage", response_model=TriageResult)
def triage(req: TriageRequest):
    try:
        return router.app_state.triage.run(req.alert_text)
    except ValueError as e:
        raise HTTPException(status_code=422, detail={"code": "NO_SKILL_MATCH", "message": str(e)})
    except LLMError as e:
        raise HTTPException(status_code=502, detail={"code": "LLM_ERROR", "message": str(e)})


@router.get("/tasks/{task_id}")
def get_task(task_id: str):
    record = router.app_state.storage.get(task_id)
    if not record:
        raise HTTPException(status_code=404, detail={"code": "NOT_FOUND", "message": "任务不存在"})
    return record
