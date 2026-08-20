"""告警研判链路与解析器测试（mock LLM，离线可跑）。"""
import pytest

from app.services.llm import LLMClient
from app.services.skill_index import SkillIndex
from app.services.storage import Storage
from app.services.triage import TriageService, _parse_model_json


@pytest.fixture(scope="module")
def svc(tmp_path_factory):
    idx = SkillIndex()
    idx.load()
    storage = Storage(tmp_path_factory.mktemp("data") / "tasks.json")
    llm = LLMClient()  # 无 Key → mock
    return TriageService(idx, storage, llm)


def test_parse_model_json_plain():
    d = _parse_model_json('{"alert_summary":"x","investigation_steps":[],"conclusion":"y","confidence":0.5}')
    assert d["alert_summary"] == "x"


def test_parse_model_json_with_fence():
    raw = '```json\n{"alert_summary":"x","confidence":0.8}\n```'
    d = _parse_model_json(raw)
    assert d["confidence"] == 0.8


def test_parse_model_json_with_noise():
    raw = '好的，结果如下：\n{"alert_summary":"x","confidence":0.6}\n以上。'
    d = _parse_model_json(raw)
    assert d["confidence"] == 0.6


def test_parse_model_json_invalid():
    with pytest.raises(ValueError):
        _parse_model_json("这不是 JSON")


def test_triage_runs_mock(svc):
    result = svc.run("检测到 LSASS 进程被异常访问，疑似凭据窃取")
    assert result.task_id
    assert result.alert_summary
    assert len(result.investigation_steps) >= 1
    assert 0.0 <= result.confidence <= 1.0
    assert "安全告警研判报告" in result.report_markdown
    assert result.recommended_skills  # 有推荐技能


def test_triage_no_skill_match(svc):
    with pytest.raises(ValueError):
        svc.run("zzzz 完全不相关的查询词 qqqq")
