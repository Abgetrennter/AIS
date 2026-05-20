from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .models import AgentProfile


class AgentConfigError(ValueError):
    """智能体配置错误。"""


DEFAULT_AGENTS_PATH = Path("configs/agents.default.json")

REQUIRED_FIELDS = {
    "id",
    "name",
    "core_drive",
    "protected_need",
    "fear",
    "speaking_style",
    "responsibility",
    "boundaries",
}


def load_agents(path: Path | None = None) -> list[AgentProfile]:
    source = path or DEFAULT_AGENTS_PATH
    try:
        raw = json.loads(source.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise AgentConfigError(f"角色配置文件不存在: {source}") from exc
    except json.JSONDecodeError as exc:
        raise AgentConfigError(f"角色配置文件不是合法 JSON: {source}") from exc

    if not isinstance(raw, list):
        raise AgentConfigError("角色配置必须是 JSON 数组")

    agents = [_agent_from_dict(index, item) for index, item in enumerate(raw)]
    ids = [agent.id for agent in agents]
    duplicated = sorted({agent_id for agent_id in ids if ids.count(agent_id) > 1})
    if duplicated:
        raise AgentConfigError(f"角色 id 重复: {', '.join(duplicated)}")

    return agents


def validate_agent(agent: AgentProfile) -> None:
    if not agent.id.strip():
        raise AgentConfigError("角色字段 id 不能为空")
    if not agent.name.strip():
        raise AgentConfigError(f"角色 {agent.id} 字段 name 不能为空")
    for field_name in (
        "core_drive",
        "protected_need",
        "fear",
        "speaking_style",
        "responsibility",
    ):
        if not getattr(agent, field_name).strip():
            raise AgentConfigError(f"角色 {agent.id} 字段 {field_name} 不能为空")
    if not agent.boundaries:
        raise AgentConfigError(f"角色 {agent.id} 字段 boundaries 至少需要一条")
    if any(not item.strip() for item in agent.boundaries):
        raise AgentConfigError(f"角色 {agent.id} 字段 boundaries 不能包含空字符串")


def _agent_from_dict(index: int, item: Any) -> AgentProfile:
    if not isinstance(item, dict):
        raise AgentConfigError(f"第 {index + 1} 个角色必须是 JSON 对象")

    missing = sorted(REQUIRED_FIELDS - item.keys())
    if missing:
        identifier = item.get("id", f"index-{index}")
        raise AgentConfigError(f"角色 {identifier} 缺少字段: {', '.join(missing)}")

    for field_name in REQUIRED_FIELDS - {"boundaries"}:
        if not isinstance(item[field_name], str):
            identifier = item.get("id", f"index-{index}")
            raise AgentConfigError(f"角色 {identifier} 字段 {field_name} 必须是字符串")

    if not isinstance(item["boundaries"], list) or not all(
        isinstance(boundary, str) for boundary in item["boundaries"]
    ):
        identifier = item.get("id", f"index-{index}")
        raise AgentConfigError(f"角色 {identifier} 字段 boundaries 必须是字符串数组")

    agent = AgentProfile(
        id=item["id"],
        name=item["name"],
        core_drive=item["core_drive"],
        protected_need=item["protected_need"],
        fear=item["fear"],
        speaking_style=item["speaking_style"],
        responsibility=item["responsibility"],
        boundaries=item["boundaries"],
    )
    validate_agent(agent)
    return agent
