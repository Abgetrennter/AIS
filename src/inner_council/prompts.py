from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .models import (
    AgentMemory,
    AgentTurnContext,
    Message,
    MessageRole,
    PromptBook,
    PromptMessageTemplate,
    PromptSection,
    PublicTurn,
    SessionRecord,
)


class PromptConfigError(ValueError):
    """提示词配置错误。"""


DEFAULT_PROMPTS_PATH = Path("configs/prompts.default.json")

PROMPT_KEYS = {
    "private_thought",
    "public_speech",
    "reflection",
    "repair_private_thought",
    "repair_public_speech",
}


def load_prompt_set(path: Path | None = None) -> PromptBook:
    source = path or DEFAULT_PROMPTS_PATH
    try:
        raw = json.loads(source.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise PromptConfigError(f"提示词配置文件不存在: {source}") from exc
    except json.JSONDecodeError as exc:
        raise PromptConfigError(f"提示词配置文件不是合法 JSON: {source}") from exc

    if not isinstance(raw, dict):
        raise PromptConfigError("提示词配置必须是 JSON 对象")

    missing = sorted(PROMPT_KEYS - raw.keys())
    if missing:
        raise PromptConfigError(f"提示词配置缺少字段: {', '.join(missing)}")

    return PromptBook(
        private_thought=_load_section(raw, "private_thought"),
        public_speech=_load_section(raw, "public_speech"),
        reflection=_load_section(raw, "reflection"),
        repair_private_thought=_load_section(raw, "repair_private_thought"),
        repair_public_speech=_load_section(raw, "repair_public_speech"),
    )


class PromptRenderer:
    def __init__(self, prompt_book: PromptBook) -> None:
        self.prompt_book = prompt_book

    def build_private_thought_messages(self, context: AgentTurnContext) -> list[Message]:
        return self.render(
            self.prompt_book.private_thought,
            _context_vars(context),
        )

    def build_public_speech_messages(
        self, context: AgentTurnContext, private_thought: str
    ) -> list[Message]:
        values = _context_vars(context)
        values["private_thought"] = private_thought
        return self.render(self.prompt_book.public_speech, values)

    def build_repair_private_thought_messages(self, raw_text: str) -> list[Message]:
        return self.render(
            self.prompt_book.repair_private_thought,
            {"raw_text": raw_text},
        )

    def build_repair_public_speech_messages(self, raw_text: str) -> list[Message]:
        return self.render(
            self.prompt_book.repair_public_speech,
            {"raw_text": raw_text},
        )

    def build_reflection_messages(self, session: SessionRecord) -> list[Message]:
        return self.render(
            self.prompt_book.reflection,
            {
                "topic": session.topic,
                "public_transcript": format_public_transcript(session.transcript),
            },
        )

    def render(self, section: PromptSection, values: dict[str, Any]) -> list[Message]:
        messages: list[Message] = []
        try:
            for template in section.messages:
                messages.append(
                    Message(
                        role=template.role,
                        content=template.content.format(**values),
                    )
                )
            return messages
        except KeyError as exc:
            raise PromptConfigError(f"提示词模板变量不存在: {exc}") from exc


def format_memory(memory: AgentMemory, limit: int = 8) -> str:
    if not memory.notes:
        return "暂无。"

    selected = memory.notes[-limit:]
    lines = [
        f"- 会话 {note.session_id} / 第 {note.round_index} 轮：{note.private_thought}"
        for note in selected
    ]
    return "\n".join(lines)


def format_public_transcript(turns: list[PublicTurn]) -> str:
    if not turns:
        return "暂无。"

    serializable = [
        {
            "round_index": turn.round_index,
            "agent_name": turn.agent_name,
            "public_speech": turn.public_speech,
        }
        for turn in turns
    ]
    return json.dumps(serializable, ensure_ascii=False, indent=2)


def format_context_stream(
    public_transcript: list[PublicTurn], own_memory: AgentMemory
) -> str:
    chunks: list[str] = ["[公开会议记录]"]
    if public_transcript:
        for turn in public_transcript:
            chunks.append(
                f"第 {turn.round_index} 轮 / {turn.agent_name}：{turn.public_speech}"
            )
    else:
        chunks.append("暂无。")

    chunks.append("\n[你自己的私有内心草稿]")
    if own_memory.notes:
        for note in own_memory.notes:
            chunks.append(f"第 {note.round_index} 轮：{note.private_thought}")
    else:
        chunks.append("暂无。")

    return "\n".join(chunks)


def _context_vars(context: AgentTurnContext) -> dict[str, str | int]:
    agent = context.agent
    return {
        "topic": context.topic,
        "round_index": context.round_index,
        "total_rounds": context.total_rounds,
        "agent_id": agent.id,
        "agent_name": agent.name,
        "agent_core_drive": agent.core_drive,
        "agent_protected_need": agent.protected_need,
        "agent_fear": agent.fear,
        "agent_speaking_style": agent.speaking_style,
        "agent_responsibility": agent.responsibility,
        "agent_boundaries": "\n".join(f"- {item}" for item in agent.boundaries),
        "own_memory": format_memory(context.own_memory),
        "public_transcript": format_public_transcript(context.public_transcript),
        "context_stream": format_context_stream(
            context.public_transcript, context.own_memory
        ),
    }


def _load_section(raw: dict[str, Any], key: str) -> PromptSection:
    value = raw.get(key)
    if not isinstance(value, dict):
        raise PromptConfigError(f"提示词字段 {key} 必须是对象")
    messages = value.get("messages")
    if not isinstance(messages, list) or not messages:
        raise PromptConfigError(f"提示词字段 {key}.messages 必须是非空数组")
    return PromptSection(
        messages=[
            _load_message_template(key, index, item)
            for index, item in enumerate(messages)
        ]
    )


def _load_message_template(
    section_key: str, index: int, item: Any
) -> PromptMessageTemplate:
    if not isinstance(item, dict):
        raise PromptConfigError(f"提示词 {section_key}.messages[{index}] 必须是对象")

    role = item.get("role")
    content = item.get("content")
    if role not in ("system", "user", "assistant"):
        raise PromptConfigError(
            f"提示词 {section_key}.messages[{index}].role 非法: {role}"
        )
    if not isinstance(content, str) or not content.strip():
        raise PromptConfigError(
            f"提示词 {section_key}.messages[{index}].content 必须是非空字符串"
        )

    return PromptMessageTemplate(role=role, content=content)
