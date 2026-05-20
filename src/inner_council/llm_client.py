from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from abc import ABC, abstractmethod

from .config import resolve_api_key
from .models import AppConfig, Message


class LLMClientError(RuntimeError):
    """在线模型调用错误。"""


class LLMClient(ABC):
    @abstractmethod
    def complete(self, messages: list[Message]) -> str:
        """返回 assistant 文本内容。"""


class OpenAICompatibleClient(LLMClient):
    def __init__(self, config: AppConfig) -> None:
        self.config = config
        self.api_key = resolve_api_key(config)

    def complete(self, messages: list[Message]) -> str:
        payload = {
            "model": self.config.model,
            "messages": [message.to_dict() for message in messages],
        }

        last_error: Exception | None = None
        attempts = self.config.retry_count + 1
        for attempt in range(1, attempts + 1):
            try:
                return self._post(payload)
            except LLMClientError as exc:
                last_error = exc
                if attempt == attempts:
                    break
                time.sleep(min(2 ** (attempt - 1), 4))

        raise LLMClientError(f"模型调用失败: {last_error}") from last_error

    def _post(self, payload: dict) -> str:
        url = self.config.base_url.rstrip("/") + "/chat/completions"
        request = urllib.request.Request(
            url=url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )

        try:
            with urllib.request.urlopen(
                request, timeout=self.config.timeout_seconds
            ) as response:
                body = response.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise LLMClientError(f"HTTP {exc.code}: {detail}") from exc
        except urllib.error.URLError as exc:
            raise LLMClientError(f"网络错误: {exc.reason}") from exc
        except TimeoutError as exc:
            raise LLMClientError("请求超时") from exc

        try:
            data = json.loads(body)
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError, json.JSONDecodeError) as exc:
            raise LLMClientError(f"响应格式不符合预期: {body[:300]}") from exc

        if not isinstance(content, str) or not content.strip():
            raise LLMClientError("模型返回了空内容")
        return content
