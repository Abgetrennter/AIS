from __future__ import annotations

import json
import os
from dataclasses import replace
from pathlib import Path
from typing import Any

from .models import AppConfig


class ConfigError(ValueError):
    """配置错误。"""


DEFAULT_ENV_PATH = Path(".env")

ENV_CONFIG_MAP = {
    "INNER_COUNCIL_PROVIDER": "provider",
    "INNER_COUNCIL_MODEL": "model",
    "INNER_COUNCIL_BASE_URL": "base_url",
    "INNER_COUNCIL_API_KEY_ENV": "api_key_env",
    "INNER_COUNCIL_TIMEOUT_SECONDS": "timeout_seconds",
    "INNER_COUNCIL_RETRY_COUNT": "retry_count",
    "INNER_COUNCIL_DEFAULT_ROUNDS": "default_rounds",
    "INNER_COUNCIL_AGENTS_PATH": "agents_path",
    "INNER_COUNCIL_PROMPTS_PATH": "prompts_path",
    "INNER_COUNCIL_DATA_DIR": "data_dir",
}

INT_FIELDS = {"timeout_seconds", "retry_count", "default_rounds"}


def load_config(
    path: Path | None = None, env_path: Path | None = DEFAULT_ENV_PATH, **overrides: Any
) -> AppConfig:
    config = AppConfig()
    raw: dict[str, Any] = {}

    if env_path is not None:
        load_env_file(env_path)

    if path is not None:
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except FileNotFoundError as exc:
            raise ConfigError(f"配置文件不存在: {path}") from exc
        except json.JSONDecodeError as exc:
            raise ConfigError(f"配置文件不是合法 JSON: {path}") from exc

    values = _normalize_config_values(raw)
    values.update(_read_env_config())
    values.update({key: value for key, value in overrides.items() if value is not None})
    values = _normalize_config_values(values)

    try:
        config = replace(config, **values)
    except TypeError as exc:
        raise ConfigError(f"配置字段不受支持: {exc}") from exc

    _validate_config(config)
    return config


def resolve_api_key(config: AppConfig) -> str:
    key = os.environ.get(config.api_key_env)
    if not key:
        raise ConfigError(
            f"缺少 API key 环境变量: {config.api_key_env}。"
            "请参考 .env.example 设置后再运行。"
        )
    return key


def load_env_file(path: Path) -> None:
    if not path.exists():
        return

    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        raise ConfigError(f"读取 .env 文件失败: {path}") from exc

    for line_number, raw_line in enumerate(lines, start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if "=" not in line:
            raise ConfigError(f".env 第 {line_number} 行缺少 '='")

        key, value = line.split("=", 1)
        key = key.strip()
        value = _strip_env_value(value.strip())
        if not key:
            raise ConfigError(f".env 第 {line_number} 行变量名为空")
        os.environ.setdefault(key, value)


def _read_env_config() -> dict[str, Any]:
    values: dict[str, Any] = {}
    for env_name, config_name in ENV_CONFIG_MAP.items():
        raw_value = os.environ.get(env_name)
        if raw_value is None or raw_value == "":
            continue
        if config_name in INT_FIELDS:
            try:
                values[config_name] = int(raw_value)
            except ValueError as exc:
                raise ConfigError(f"环境变量 {env_name} 必须是整数") from exc
        else:
            values[config_name] = raw_value
    return values


def _strip_env_value(value: str) -> str:
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
        return value[1:-1]
    return value


def _normalize_config_values(values: dict[str, Any]) -> dict[str, Any]:
    normalized = dict(values)
    for key in ("agents_path", "prompts_path", "data_dir"):
        if key in normalized and normalized[key] is not None:
            normalized[key] = Path(normalized[key])
    return normalized


def _validate_config(config: AppConfig) -> None:
    if not config.model.strip():
        raise ConfigError("配置字段 model 不能为空")
    if not config.base_url.strip():
        raise ConfigError("配置字段 base_url 不能为空")
    if not config.api_key_env.strip():
        raise ConfigError("配置字段 api_key_env 不能为空")
    if config.timeout_seconds <= 0:
        raise ConfigError("配置字段 timeout_seconds 必须大于 0")
    if config.retry_count < 0:
        raise ConfigError("配置字段 retry_count 不能小于 0")
    if config.default_rounds <= 0:
        raise ConfigError("配置字段 default_rounds 必须大于 0")
