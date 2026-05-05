"""Multi-strategy JSON parsing for LLM outputs.

Adapted from IRIS src/agents/base.py:47-87 (_extract_json_data) and
ResearchAgent code/pipelines/agents/base.py:19-47 (_parse_sections_with_repair).
"""

from __future__ import annotations

import json
import re
from typing import Any


_CODE_BLOCK_RE = re.compile(r"```(?:json)?\s*([\s\S]+?)```", re.IGNORECASE)


def _balanced_slice(text: str, open_ch: str, close_ch: str) -> str | None:
    start = text.find(open_ch)
    if start == -1:
        return None
    depth = 0
    for i, ch in enumerate(text[start:], start=start):
        if ch == open_ch:
            depth += 1
        elif ch == close_ch:
            depth -= 1
            if depth == 0:
                return text[start : i + 1]
    return None


def extract_json(text: str) -> Any | None:
    """Try several strategies to recover a JSON value from raw LLM output.

    1. Direct json.loads.
    2. Unwrap the first fenced code block and retry.
    3. Slice the outermost balanced {..} or [..] and retry.
    """
    text = (text or "").strip()
    if not text:
        return None

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    block_match = _CODE_BLOCK_RE.search(text)
    if block_match:
        try:
            return json.loads(block_match.group(1).strip())
        except json.JSONDecodeError:
            pass

    for open_ch, close_ch in (("{", "}"), ("[", "]")):
        sliced = _balanced_slice(text, open_ch, close_ch)
        if sliced:
            try:
                return json.loads(sliced)
            except json.JSONDecodeError:
                continue

    return None


def parse_json_safe(text: str, default: Any = None) -> Any:
    value = extract_json(text)
    if value is None:
        return default if default is not None else {}
    return value
