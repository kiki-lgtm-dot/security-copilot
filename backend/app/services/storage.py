"""任务持久化：结构化 JSON 文件，schema 版本 + 原子写入。"""
import json
import os
import time
import uuid
from pathlib import Path

from ..core.config import DATA_DIR, TASKS_FILE

SCHEMA_VERSION = 1


class Storage:
    def __init__(self, path: Path = TASKS_FILE):
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._cache = self._load()

    def _load(self) -> dict:
        if not self.path.exists():
            return {"schema_version": SCHEMA_VERSION, "tasks": {}}
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
            if "tasks" not in data:
                data["tasks"] = {}
            return data
        except (json.JSONDecodeError, OSError):
            # 损坏处理：备份损坏文件，重建空库
            corrupt = self.path.with_suffix(".corrupt")
            try:
                self.path.rename(corrupt)
            except OSError:
                pass
            return {"schema_version": SCHEMA_VERSION, "tasks": {}}

    def _flush(self):
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self._cache, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, self.path)  # 原子替换

    def create(self, record: dict) -> str:
        task_id = record.get("id") or uuid.uuid4().hex[:12]
        record["id"] = task_id
        record["created_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
        self._cache["tasks"][task_id] = record
        self._flush()
        return task_id

    def get(self, task_id: str) -> dict:
        return self._cache["tasks"].get(task_id)

    def update(self, task_id: str, record: dict):
        """更新已存在任务并落盘。"""
        self._cache["tasks"][task_id] = record
        self._flush()
