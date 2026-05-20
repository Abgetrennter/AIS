from __future__ import annotations

import json
from dataclasses import asdict, replace
from datetime import datetime
from pathlib import Path
from uuid import uuid4
from zoneinfo import ZoneInfo

from .models import (
    AgentMemory,
    AgentProfile,
    PrivateNote,
    ProcessReflection,
    PublicTurn,
    SessionAgent,
    SessionRecord,
)


class StorageError(RuntimeError):
    """本地存储错误。"""


class JsonStorage:
    def __init__(self, data_dir: Path) -> None:
        self.data_dir = data_dir
        self.sessions_dir = data_dir / "sessions"
        self.memory_dir = data_dir / "memory"

    def create_session(
        self, topic: str, agents: list[AgentProfile], rounds: int
    ) -> SessionRecord:
        session = SessionRecord(
            id=_new_session_id(),
            topic=topic,
            created_at=now_iso(),
            rounds=rounds,
            agents=[SessionAgent(id=agent.id, name=agent.name) for agent in agents],
        )
        self._write_session(session)
        return session

    def append_public_turn(
        self, session: SessionRecord, turn: PublicTurn
    ) -> SessionRecord:
        updated = replace(session, transcript=[*session.transcript, turn])
        self._write_session(updated)
        return updated

    def append_private_thought(self, agent_id: str, note: PrivateNote) -> AgentMemory:
        memory = self.load_agent_memory(agent_id)
        updated = AgentMemory(agent_id=agent_id, notes=[*memory.notes, note])
        self._write_json(self._memory_path(agent_id), asdict(updated))
        return updated

    def save_reflection(
        self, session: SessionRecord, reflection: ProcessReflection
    ) -> SessionRecord:
        updated = replace(session, reflection=reflection)
        self._write_session(updated)
        return updated

    def load_agent_memory(self, agent_id: str) -> AgentMemory:
        path = self._memory_path(agent_id)
        if not path.exists():
            return AgentMemory(agent_id=agent_id)
        data = self._read_json(path)
        notes = [
            PrivateNote(
                session_id=item["session_id"],
                topic=item["topic"],
                round_index=item["round_index"],
                private_thought=item["private_thought"],
                created_at=item["created_at"],
            )
            for item in data.get("notes", [])
        ]
        return AgentMemory(agent_id=data.get("agent_id", agent_id), notes=notes)

    def _write_session(self, session: SessionRecord) -> None:
        self._write_json(self.sessions_dir / f"{session.id}.json", asdict(session))

    def _memory_path(self, agent_id: str) -> Path:
        return self.memory_dir / f"{agent_id}.json"

    def _read_json(self, path: Path) -> dict:
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except OSError as exc:
            raise StorageError(f"读取文件失败: {path}") from exc
        except json.JSONDecodeError as exc:
            raise StorageError(f"文件不是合法 JSON: {path}") from exc

    def _write_json(self, path: Path, data: dict) -> None:
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(
                json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
        except OSError as exc:
            raise StorageError(f"写入文件失败: {path}") from exc


def now_iso() -> str:
    return datetime.now(tz=ZoneInfo("Asia/Shanghai")).isoformat(timespec="seconds")


def _new_session_id() -> str:
    stamp = datetime.now(tz=ZoneInfo("Asia/Shanghai")).strftime("%Y%m%d-%H%M%S")
    return f"{stamp}-{uuid4().hex[:6]}"
