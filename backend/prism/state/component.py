"""ComponentState — one of [P]roblem / [M]ethod / [E]xperiment.

Slide 8: the PRISM Tripartite Object decomposes a research idea into three
independently-scorable components. Each component carries its own text,
rationale, and 5-dimensional score vector.
"""

from __future__ import annotations

from pydantic import BaseModel, Field


DIMENSIONS: tuple[str, ...] = (
    "novelty",
    "feasibility",
    "clarity",
    "grounding",
    "impact",
)

COMPONENTS: tuple[str, ...] = ("problem", "method", "experiment")


class ComponentState(BaseModel):
    """A single component (P, M, or E) of the Tripartite Object."""

    text: str = Field(default="", description="The component's main content.")
    rationale: str = Field(
        default="",
        description="Justification for this formulation — the 'why' behind the text.",
    )
    scores: dict[str, int] = Field(
        default_factory=lambda: {d: 0 for d in DIMENSIONS},
        description="5-dim validator scores (0-10) keyed by DIMENSIONS.",
    )
    feedback: dict[str, str] = Field(
        default_factory=lambda: {d: "" for d in DIMENSIONS},
        description="Per-dimension narrative feedback from validators.",
    )

    def mean_score(self) -> float:
        if not self.scores:
            return 0.0
        return sum(self.scores.values()) / len(self.scores)

    def low_dimensions(self, threshold: int = 6) -> list[str]:
        """Return dimensions scoring below threshold (slide 11 targeting)."""
        return [d for d, s in self.scores.items() if s and s < threshold]

    def is_empty(self) -> bool:
        return not self.text.strip()
