"""One validator = one (component, dimension) LLM call."""

from __future__ import annotations

from dataclasses import dataclass

from prism.llm.client import LLMClient, LLMMessage, get_client
from prism.llm.prompts import get_prompt, system_prompt
from prism.state import TripartiteObject
from prism.utils.logger import get_logger
from prism.validators.dimensions import DIMENSION_RUBRICS

log = get_logger()


@dataclass
class ValidationResult:
    component: str
    dimension: str
    score: int
    feedback: str


def _clamp_score(val) -> int:
    try:
        n = int(val)
    except (TypeError, ValueError):
        try:
            n = int(float(val))
        except (TypeError, ValueError):
            return 5
    return max(0, min(10, n))


def validate_one(
    state: TripartiteObject,
    component: str,
    dimension: str,
    client: LLMClient | None = None,
) -> ValidationResult:
    client = client or get_client()
    target = state.component(component)
    if target.is_empty():
        return ValidationResult(component, dimension, 0, "(component empty — cannot score)")

    prompt_tpl = get_prompt("validator.evaluate")
    prompt = prompt_tpl.format(
        component=component,
        dimension=dimension,
        rubric=DIMENSION_RUBRICS[dimension],
        problem_text=state.problem.text or "(empty)",
        method_text=state.method.text or "(empty)",
        experiment_text=state.experiment.text or "(empty)",
        target_text=target.text,
    )
    messages = [
        LLMMessage("system", system_prompt("validator")),
        LLMMessage("user", prompt),
    ]
    raw = client.chat_json(messages, temperature=0.2, max_tokens=400)
    score = _clamp_score(raw.get("score"))
    feedback = str(raw.get("feedback", "")).strip() or "(no feedback)"
    return ValidationResult(component, dimension, score, feedback)
