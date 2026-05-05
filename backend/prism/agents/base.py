"""BaseAgent — shared LLM wrapper, JSON repair, memory-aware formatting."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from prism.llm.client import LLMClient, LLMMessage, get_client
from prism.llm.prompts import get_prompt, system_prompt
from prism.state import ComponentState, TripartiteObject
from prism.utils.logger import get_logger

log = get_logger()


@dataclass
class AgentResult:
    text: str
    rationale: str
    raw: dict[str, Any]


class BaseAgent:
    """Every PRISM agent inherits this.

    Subclasses set `role` to one of the system-prompt keys, e.g. 'problem_agent'.
    """

    role: str = "problem_agent"
    temperature: float = 0.7
    max_tokens: int = 1200

    def __init__(self, client: LLMClient | None = None) -> None:
        self.client = client or get_client()

    # ---------- LLM call helpers ----------

    def _call_json(self, prompt: str, *, temperature: float | None = None) -> dict:
        messages = [
            LLMMessage("system", system_prompt(self.role)),
            LLMMessage("user", prompt),
        ]
        return self.client.chat_json(
            messages,
            temperature=temperature if temperature is not None else self.temperature,
            max_tokens=self.max_tokens,
        )

    def _result(self, raw: dict) -> AgentResult:
        text = str(raw.get("text", "") or "").strip()
        rationale = str(raw.get("rationale", "") or "").strip()
        if not text:
            log.warning(f"{self.role} returned empty text; using rationale as text fallback.")
            text = rationale or "(agent returned no text)"
        return AgentResult(text=text, rationale=rationale, raw=raw)

    # ---------- Prompt formatting ----------

    @staticmethod
    def _format_low_feedback(component: ComponentState) -> str:
        low = component.low_dimensions(threshold=6)
        if not low:
            return "(no dimensions below threshold — but still improve weakest scoring one)"
        lines = []
        for dim in low:
            fb = component.feedback.get(dim, "")
            lines.append(f"- {dim} ({component.scores.get(dim, 0)}/10): {fb}")
        return "\n".join(lines)

    @staticmethod
    def _format_memory(state: TripartiteObject) -> str:
        mem = state.memory.snapshot()
        if not any(mem.values()):
            return "(empty)"
        parts = []
        if mem["last_query"]:
            parts.append(f"last_query: {mem['last_query']}")
        if mem["problematic_aspects"]:
            parts.append(
                "problematic_aspects: " + ", ".join(mem["problematic_aspects"])
            )
        if mem["action_count"]:
            ac = ", ".join(f"{k}={v}" for k, v in mem["action_count"].items())
            parts.append(f"action_count: {ac}")
        return " | ".join(parts)

    def prompt(self, key: str) -> str:
        return get_prompt(f"{self.role}.{key}")
