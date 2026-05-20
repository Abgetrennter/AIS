from __future__ import annotations

import json
import re
from typing import Any

from .models import PrivateThoughtResult, ProcessReflection, PublicSpeechResult


class ParseError(ValueError):
    """模型输出解析错误。"""


def parse_private_thought(raw_text: str) -> PrivateThoughtResult:
    data = _load_json_object(raw_text)
    private_thought = _required_string(data, "private_thought")
    return PrivateThoughtResult(private_thought=private_thought)


def parse_public_speech(raw_text: str) -> PublicSpeechResult:
    data = _load_json_object(raw_text)
    public_speech = _required_string(data, "public_speech")
    return PublicSpeechResult(public_speech=public_speech)


def parse_reflection(raw_text: str) -> ProcessReflection:
    data = _load_json_object(raw_text)
    return ProcessReflection(
        tensions=_required_string_list(data, "tensions"),
        repeated_themes=_required_string_list(data, "repeated_themes"),
        overlooked_voices=_required_string_list(data, "overlooked_voices"),
        unresolved_questions=_required_string_list(data, "unresolved_questions"),
        closing_observation=_required_string(data, "closing_observation"),
    )


def _load_json_object(raw_text: str) -> dict[str, Any]:
    text = _strip_code_fence(raw_text.strip())
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ParseError(f"模型输出不是合法 JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise ParseError("模型输出必须是 JSON 对象")
    return data


def _strip_code_fence(text: str) -> str:
    match = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", text, re.DOTALL)
    if match:
        return match.group(1).strip()
    return text


def _required_string(data: dict[str, Any], field_name: str) -> str:
    value = data.get(field_name)
    if not isinstance(value, str) or not value.strip():
        raise ParseError(f"字段 {field_name} 必须是非空字符串")
    return value.strip()


def _required_string_list(data: dict[str, Any], field_name: str) -> list[str]:
    value = data.get(field_name)
    if not isinstance(value, list):
        raise ParseError(f"字段 {field_name} 必须是字符串数组")
    cleaned: list[str] = []
    for item in value:
        if not isinstance(item, str) or not item.strip():
            raise ParseError(f"字段 {field_name} 不能包含空项")
        cleaned.append(item.strip())
    return cleaned
