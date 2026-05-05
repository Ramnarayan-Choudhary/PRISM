"""TrajectoryMemory — restores the Markov property for LLM-MCTS.

Slide 10: S*_t = [Text + TrajectoryMemory_{1..t}] so that
P(S*_{t+1} | S*_t) ≈ Markov.

Three fields:
  - last_query:          blocks duplicate S2 retrievals
  - problematic_aspects: caches low-scoring (component, dim) pairs; prevents
                         redundant refinements of already-addressed weaknesses
  - action_count:        bounds wasted compute on dead-end action types
"""

from __future__ import annotations

from pydantic import BaseModel, Field

MEMORY_CAP = 8  # bounded FIFO for problematic_aspects


class TrajectoryMemory(BaseModel):
    last_query: str | None = Field(
        default=None, description="Most recent literature query issued."
    )
    problematic_aspects: list[str] = Field(
        default_factory=list,
        description="Recent low-scoring '<component>.<dim>' tags (bounded FIFO).",
    )
    action_count: dict[str, int] = Field(
        default_factory=dict,
        description="Cumulative count per action type along this trajectory.",
    )

    def record_query(self, query: str) -> None:
        self.last_query = query

    def record_problem(self, component: str, dimension: str) -> None:
        tag = f"{component}.{dimension}"
        if tag in self.problematic_aspects:
            self.problematic_aspects.remove(tag)
        self.problematic_aspects.append(tag)
        if len(self.problematic_aspects) > MEMORY_CAP:
            self.problematic_aspects = self.problematic_aspects[-MEMORY_CAP:]

    def record_action(self, action: str) -> None:
        self.action_count[action] = self.action_count.get(action, 0) + 1

    def is_duplicate_query(self, query: str) -> bool:
        return self.last_query is not None and query.strip() == self.last_query.strip()

    def action_used(self, action: str) -> int:
        return self.action_count.get(action, 0)

    def total_actions(self) -> int:
        return sum(self.action_count.values())

    def snapshot(self) -> dict:
        return {
            "last_query": self.last_query,
            "problematic_aspects": list(self.problematic_aspects),
            "action_count": dict(self.action_count),
        }
