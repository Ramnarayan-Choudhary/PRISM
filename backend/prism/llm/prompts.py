"""Load prompts.yaml once, expose a dotted-key lookup."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

_PROMPTS_PATH = Path(__file__).with_name("prompts.yaml")


@lru_cache(maxsize=1)
def _load() -> dict:
    return yaml.safe_load(_PROMPTS_PATH.read_text(encoding="utf-8"))


def get_prompt(key: str) -> str:
    """Look up a dotted-path prompt, e.g. 'problem_agent.generate'."""
    node: Any = _load()
    for part in key.split("."):
        if not isinstance(node, dict) or part not in node:
            raise KeyError(f"prompt key not found: {key}")
        node = node[part]
    if not isinstance(node, str):
        raise TypeError(f"prompt at {key} is not a string")
    return node


def system_prompt(agent: str) -> str:
    return get_prompt(f"system.{agent}")
