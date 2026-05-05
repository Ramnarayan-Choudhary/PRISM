"""BaseAgent: OpenAI wrapper with 5-method JSON extraction and LLM repair."""
from __future__ import annotations

import json
import os
import re
import time
from typing import Any

from openai import OpenAI

_client: OpenAI | None = None


def get_client() -> OpenAI:
    global _client
    if _client is None:
        _client = OpenAI(api_key=os.environ["OPENAI_API_KEY"])
    return _client


def _extract_json(text: str, required_keys: list[str] | None = None) -> dict:
    """5-method JSON extraction (IRIS-style robustness).

    Method 1: direct parse
    Method 2: JSON code fence
    Method 3: balanced brace scan
    Method 4: lenient regex for outermost {...}
    Method 5: LLM repair call
    """
    cleaned = text.strip()

    # Method 1: direct parse
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        pass

    # Method 2: ```json ... ``` or ``` ... ``` fence
    m = re.search(r"```(?:json)?\s*(\{[\s\S]*?\})\s*```", cleaned, re.IGNORECASE)
    if m:
        try:
            return json.loads(m.group(1))
        except json.JSONDecodeError:
            pass

    # Method 3: balanced brace scan (first complete {...})
    depth, start = 0, -1
    for i, ch in enumerate(cleaned):
        if ch == "{":
            if depth == 0:
                start = i
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0 and start != -1:
                try:
                    return json.loads(cleaned[start: i + 1])
                except json.JSONDecodeError:
                    start = -1  # keep scanning

    # Method 4: lenient — strip markdown commentary around outer braces
    m = re.search(r"\{[\s\S]+\}", cleaned)
    if m:
        candidate = m.group(0)
        # Fix common escaping issues
        candidate = candidate.replace('\n', '\\n').replace('\t', '\\t')
        try:
            return json.loads(candidate)
        except json.JSONDecodeError:
            pass

    # Method 5: LLM repair — ask the model to reformat
    if required_keys:
        keys_str = ", ".join(f'"{k}"' for k in required_keys)
        repair_prompt = (
            f"The following text is a malformed JSON response. "
            f"Reformat it as valid JSON with exactly these keys: [{keys_str}]. "
            f"Preserve all content. Return only the JSON object, nothing else.\n\n"
            f"MALFORMED TEXT:\n{text[:2000]}"
        )
        try:
            resp = get_client().chat.completions.create(
                model="gpt-4o",
                messages=[
                    {"role": "system", "content": "You repair malformed JSON. Return only valid JSON."},
                    {"role": "user", "content": repair_prompt},
                ],
                temperature=0,
                max_tokens=2000,
                response_format={"type": "json_object"},
            )
            repaired = resp.choices[0].message.content or ""
            return json.loads(repaired)
        except Exception:
            pass

    raise ValueError(f"All 5 JSON extraction methods failed. Text: {text[:400]}")


class BaseAgent:
    model: str = "gpt-4o"
    temperature: float = 0.7
    system_prompt: str = "You are a helpful research assistant. Always respond in JSON."
    _required_keys: list[str] | None = None  # set in subclass for repair fallback

    def call(self, messages: list[dict], json_mode: bool = True) -> str:
        kwargs: dict[str, Any] = dict(
            model=self.model,
            messages=[{"role": "system", "content": self.system_prompt}] + messages,
            temperature=self.temperature,
            max_tokens=4000,
        )
        if json_mode:
            kwargs["response_format"] = {"type": "json_object"}
        for attempt in range(4):
            try:
                resp = get_client().chat.completions.create(**kwargs)
                return resp.choices[0].message.content or ""
            except Exception as e:
                if attempt == 3:
                    raise
                time.sleep(4 ** attempt)

    def call_json(self, messages: list[dict]) -> dict:
        text = self.call(messages, json_mode=True)
        return _extract_json(text, required_keys=self._required_keys)
