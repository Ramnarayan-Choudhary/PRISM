"""The 15 validation jobs = 5 dimensions × 3 components.

Slide 11: 15 independent LLM validators run in parallel. Each job is
(component, dimension) and maps to one row of `validator.rubric` in prompts.yaml.
"""

from __future__ import annotations

from prism.llm.prompts import get_prompt
from prism.state.component import COMPONENTS, DIMENSIONS


def _load_rubrics() -> dict[str, str]:
    return {d: get_prompt(f"validator.rubric.{d}") for d in DIMENSIONS}


DIMENSION_RUBRICS: dict[str, str] = _load_rubrics()

JOBS: tuple[tuple[str, str], ...] = tuple(
    (component, dim) for component in COMPONENTS for dim in DIMENSIONS
)

# Weights used when reducing 15D → scalar reward. Balanced by default; can be
# overridden in config/default.yaml.
DEFAULT_WEIGHTS: dict[str, float] = {f"{c}.{d}": 1.0 for c, d in JOBS}
