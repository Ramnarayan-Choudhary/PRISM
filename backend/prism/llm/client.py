"""OpenAI gpt-4o client — JSON mode, retries, cost tracking.

Single source of truth for every LLM call in PRISM. Agents, validators, and
JSON-repair all go through `LLMClient.chat()` / `LLMClient.chat_json()`.
"""

from __future__ import annotations

import os
import threading
from dataclasses import dataclass
from typing import Iterable

from openai import OpenAI
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from prism.utils.json_repair import extract_json
from prism.utils.logger import CostTracker, get_logger

log = get_logger()


@dataclass
class LLMMessage:
    role: str  # "system" | "user" | "assistant"
    content: str

    def to_dict(self) -> dict:
        return {"role": self.role, "content": self.content}


_COST = CostTracker()
_CLIENT_SINGLETON: "LLMClient | None" = None
_LOCK = threading.Lock()


class LLMClient:
    """Thin wrapper around the OpenAI SDK with JSON-mode + retry + cost."""

    def __init__(self, api_key: str | None = None, model: str | None = None) -> None:
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY", "")
        self.model = model or os.environ.get("OPENAI_MODEL", "gpt-4o")
        self._client: OpenAI | None = None

    def _ensure(self) -> OpenAI:
        if not self.api_key:
            raise RuntimeError(
                "OPENAI_API_KEY is not set. Copy .env.example to .env or export it."
            )
        if self._client is None:
            self._client = OpenAI(api_key=self.api_key)
        return self._client

    @retry(
        reraise=True,
        retry=retry_if_exception_type(Exception),
        wait=wait_exponential(multiplier=1, min=2, max=30),
        stop=stop_after_attempt(4),
    )
    def _raw_chat(
        self,
        messages: list[dict],
        *,
        temperature: float,
        max_tokens: int,
        json_mode: bool,
    ):
        client = self._ensure()
        kwargs: dict = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}
        return client.chat.completions.create(**kwargs)

    def chat(
        self,
        messages: Iterable[LLMMessage | dict],
        *,
        temperature: float = 0.7,
        max_tokens: int = 1500,
        json_mode: bool = False,
    ) -> str:
        payload = [m.to_dict() if isinstance(m, LLMMessage) else m for m in messages]
        response = self._raw_chat(
            payload,
            temperature=temperature,
            max_tokens=max_tokens,
            json_mode=json_mode,
        )
        usage = getattr(response, "usage", None)
        if usage is not None:
            _COST.record(self.model, usage.prompt_tokens, usage.completion_tokens)
        content = response.choices[0].message.content or ""
        return content

    def chat_json(
        self,
        messages: Iterable[LLMMessage | dict],
        *,
        temperature: float = 0.3,
        max_tokens: int = 1500,
        default: dict | None = None,
    ) -> dict:
        """Chat with JSON mode enabled; recovers from malformed output."""
        text = self.chat(
            messages,
            temperature=temperature,
            max_tokens=max_tokens,
            json_mode=True,
        )
        parsed = extract_json(text)
        if isinstance(parsed, dict):
            return parsed
        if isinstance(parsed, list):
            return {"items": parsed}
        log.warning("LLM returned non-JSON despite JSON mode; falling back.")
        return default if default is not None else {"raw": text}

    def cost_snapshot(self) -> dict:
        return _COST.snapshot()


def get_client() -> LLMClient:
    global _CLIENT_SINGLETON
    with _LOCK:
        if _CLIENT_SINGLETON is None:
            _CLIENT_SINGLETON = LLMClient()
    return _CLIENT_SINGLETON
