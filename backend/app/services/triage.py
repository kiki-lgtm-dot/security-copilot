"""告警研判主链路：检索 → Gate → 加载技能正文 → LLM 生成 → 校验 → 落盘。"""
import json
import re
from pathlib import Path
from typing import List

from ..core.config import SKILLS_REPO, LLM_MAX_RETRIES
from ..core.gate import classify
from ..schemas.models import SkillMatch, TriageResult
from .llm import LLMClient, LLMError
from .skill_index import SkillIndex
from .storage import Storage

_PROMPT_PATH = Path(__file__).parent / "prompts" / "triage.txt"


def _load_skill_body(path: str, max_chars: int = 3000) -> str:
    """加载技能正文摘要（去掉 frontmatter）。"""
    md = SKILLS_REPO / path / "SKILL.md"
    if not md.exists():
        return ""
    text = md.read_text(encoding="utf-8", errors="ignore")
    # 去掉 frontmatter
    text = re.sub(r"^---\n.*?\n---\n?", "", text, flags=re.S)
    return text[:max_chars]


def _build_report(result: TriageResult) -> str:
    """生成 Markdown 报告。"""
    steps = "\n".join(
        f"{s.step_number}. **{s.action}**（工具：{s.tool}）\n   - 期望输出：{s.expected_output}"
        for s in result.investigation_steps
    )
    skills = "\n".join(f"- `{s.name}`（{s.subdomain}）" for s in result.recommended_skills)
    mitre = ", ".join(result.mitre_attack) or "（无）"
    nist = ", ".join(result.nist_csf) or "（无）"
    evidence = "\n".join(f"- {e}" for e in result.evidence) or "（无）"
    return f"""# 安全告警研判报告

## 一、告警概述
{result.alert_summary}

## 二、推荐技能
{skills}

## 三、排查步骤
{steps}

## 四、结论与置信度
{result.conclusion}

置信度：{result.confidence:.0%}

## 五、标准映射
- MITRE ATT&CK：{mitre}
- NIST CSF：{nist}

## 六、证据清单
{evidence}
"""


class TriageService:
    def __init__(self, index: SkillIndex, storage: Storage, llm: LLMClient):
        self.index = index
        self.storage = storage
        self.llm = llm
        self.system_prompt = _PROMPT_PATH.read_text(encoding="utf-8")

    def run(self, alert_text: str) -> TriageResult:
        # 1. 检索
        allowed, blocked = self.index.search(alert_text, limit=5)
        if not allowed:
            raise ValueError("未检索到相关技能，请换一种描述告警现象（如补充进程名、端口、行为关键词）")

        # 2. 组装技能材料
        skill_matches: List[SkillMatch] = []
        skill_bodies = []
        for score, reasons, rec in allowed:
            skill_matches.append(SkillMatch(
                name=rec.name,
                description=rec.description[:200],
                subdomain=rec.subdomain,
                category=rec.category,
                score=round(score, 2),
                match_reasons=reasons[:3],
            ))
            body = _load_skill_body(rec.path)
            if body:
                skill_bodies.append(f"### 技能：{rec.name}\n{body}")

        content = f"【告警内容】\n{alert_text}\n\n【推荐技能材料】\n" + "\n\n".join(skill_bodies)

        # 3. 调用 LLM（有限重试 + 宽容解析）
        parsed = self._call_llm_with_retry(content)

        # 4. 组装结果
        result = TriageResult(
            task_id="",
            alert_summary=parsed["alert_summary"],
            recommended_skills=skill_matches,
            investigation_steps=parsed["investigation_steps"],
            conclusion=parsed["conclusion"],
            confidence=parsed["confidence"],
            mitre_attack=parsed.get("mitre_attack", []),
            nist_csf=parsed.get("nist_csf", []),
            evidence=parsed.get("evidence", []),
            report_markdown="",
        )
        result.report_markdown = _build_report(result)

        # 5. 落盘
        record = result.model_dump()
        record["blocked_skills"] = blocked
        task_id = self.storage.create(record)
        result.task_id = task_id
        record["id"] = task_id
        self.storage.update(task_id, record)
        return result

    def _call_llm_with_retry(self, content: str) -> dict:
        last_err = None
        for attempt in range(LLM_MAX_RETRIES + 1):
            try:
                raw = self.llm.chat(self.system_prompt, content)
                return _parse_model_json(raw)
            except (LLMError, ValueError) as e:
                last_err = e
        raise LLMError(f"模型输出无法解析（已重试 {LLM_MAX_RETRIES} 次）：{last_err}")


def _parse_model_json(raw: str) -> dict:
    """宽容解析模型输出：兼容 markdown 代码块包裹、前后杂质。"""
    text = raw.strip()
    # 去掉 ```json ... ``` 包裹
    fence = re.search(r"```(?:json)?\s*(.*?)```", text, flags=re.S)
    if fence:
        text = fence.group(1).strip()
    else:
        # 截取第一个 { 到最后一个 }
        start, end = text.find("{"), text.rfind("}")
        if start != -1 and end != -1 and end > start:
            text = text[start:end + 1]
    data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError("模型输出不是 JSON 对象")
    return data
