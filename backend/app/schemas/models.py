"""Pydantic 输入/输出结构。"""
from typing import List, Optional
from pydantic import BaseModel, Field


class SkillSearchRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=500)
    limit: int = Field(5, ge=1, le=20)


class SkillMatch(BaseModel):
    name: str
    description: str
    subdomain: str
    category: str  # defensive / offensive
    score: float
    match_reasons: List[str]


class SkillSearchResponse(BaseModel):
    results: List[SkillMatch]
    blocked: List[str] = []  # 被授权 Gate 拦截的攻击性技能名


class TriageRequest(BaseModel):
    alert_text: str = Field(..., min_length=5, max_length=20000)


class InvestigationStep(BaseModel):
    step_number: int
    action: str
    tool: str
    expected_output: str


class TriageResult(BaseModel):
    task_id: str
    alert_summary: str
    recommended_skills: List[SkillMatch]
    investigation_steps: List[InvestigationStep]
    conclusion: str
    confidence: float = Field(..., ge=0.0, le=1.0)
    mitre_attack: List[str] = []
    nist_csf: List[str] = []
    evidence: List[str] = []
    report_markdown: str


class ErrorResponse(BaseModel):
    error: dict
