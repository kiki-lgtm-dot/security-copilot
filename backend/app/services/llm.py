"""LLM 调用封装：DeepSeek（OpenAI 兼容）与 mock 模式。"""
import json
import time

import httpx

from ..core import config


class LLMError(Exception):
    """统一的 LLM 调用错误。"""


class LLMClient:
    """OpenAI 兼容的 chat completions 客户端。无 Key 时走 mock。"""

    def __init__(self):
        self.api_key = config.DEEPSEEK_API_KEY
        self.base_url = config.DEEPSEEK_BASE_URL.rstrip("/")
        self.model = config.DEEPSEEK_MODEL
        self.timeout = config.LLM_TIMEOUT

    @property
    def is_mock(self) -> bool:
        return not self.api_key

    def chat(self, system: str, user: str) -> str:
        """返回模型文本输出。失败抛 LLMError。"""
        if self.is_mock:
            return self._mock_response(user)
        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": 0.2,
        }
        try:
            resp = httpx.post(url, json=payload, headers=headers, timeout=self.timeout)
            resp.raise_for_status()
            data = resp.json()
            return data["choices"][0]["message"]["content"]
        except httpx.HTTPStatusError as e:
            raise LLMError(f"模型接口返回 {e.response.status_code}") from e
        except (httpx.HTTPError, KeyError, IndexError, ValueError) as e:
            raise LLMError(f"模型调用失败：{type(e).__name__}") from e

    @staticmethod
    def _mock_response(user: str) -> str:
        """无 Key 时的确定性 mock 输出，格式与真实 prompt 要求一致。"""
        return json.dumps({
            "alert_summary": f"（MOCK）对告警的初步研判：{user[:80]}...",
            "investigation_steps": [
                {"step_number": 1, "action": "确认告警来源与时间线，核对是否为误报", "tool": "SIEM 日志检索", "expected_output": "告警时间线"},
                {"step_number": 2, "action": "按推荐技能执行取证排查", "tool": "推荐技能 Workflow", "expected_output": "取证结果"},
                {"step_number": 3, "action": "交叉验证证据并形成结论", "tool": "人工复核", "expected_output": "结论与置信度"},
            ],
            "conclusion": "（MOCK）当前为无真实模型 Key 的占位结果，请配置 DEEPSEEK_API_KEY 后重新研判。",
            "confidence": 0.5,
            "mitre_attack": ["T1003"],
            "nist_csf": ["RS.AN-03"],
            "evidence": ["（MOCK）占位证据"],
        }, ensure_ascii=False)
