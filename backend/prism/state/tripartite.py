"""TripartiteObject — the PRISM MCTS node state.

Slide 8 schema, implemented literally:

    {
      "prsm_id":  "0xPME2a2b3c4",
      "timestamp": "2023-10-27T19:00:00Z",
      "[P] problem_rationale":    {...},
      "[M] method_rationale":     {...},
      "[E] experiment_rationale": {...},
      "meta": { "ucb_scores": {...}, "trajectory_path": [...] }
    }
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from pydantic import BaseModel, Field

from prism.state.component import ComponentState, DIMENSIONS
from prism.state.memory import TrajectoryMemory
from prism.state.meta import MetaState


def _new_prsm_id() -> str:
    return "prsm_" + uuid.uuid4().hex[:10]


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class TripartiteObject(BaseModel):
    """Single MCTS node = structured research-idea state."""

    prsm_id: str = Field(default_factory=_new_prsm_id)
    timestamp: str = Field(default_factory=_now)
    topic: str = Field(
        default="",
        description="The original seed topic — preserved across the trajectory.",
    )
    problem: ComponentState = Field(default_factory=ComponentState)
    method: ComponentState = Field(default_factory=ComponentState)
    experiment: ComponentState = Field(default_factory=ComponentState)
    memory: TrajectoryMemory = Field(default_factory=TrajectoryMemory)
    meta: MetaState = Field(default_factory=MetaState)

    def component(self, name: str) -> ComponentState:
        return getattr(self, name)

    def fifteen_d_vector(self) -> dict[str, int]:
        """Return flat 15-entry dict keyed 'component.dim'."""
        out: dict[str, int] = {}
        for c in ("problem", "method", "experiment"):
            for d in DIMENSIONS:
                out[f"{c}.{d}"] = self.component(c).scores.get(d, 0)
        return out

    def mean_15d(self, weights: dict[str, float] | None = None) -> float:
        """Weighted mean of the 15 dimension scores (0-10 scale)."""
        scores = self.fifteen_d_vector()
        if not scores:
            return 0.0
        if weights is None:
            return sum(scores.values()) / len(scores)
        total_w = sum(weights.get(k, 1.0) for k in scores)
        if total_w == 0:
            return 0.0
        return sum(scores[k] * weights.get(k, 1.0) for k in scores) / total_w

    def reward(self, weights: dict[str, float] | None = None) -> float:
        """Normalised 0-1 reward for MCTS backprop."""
        return self.mean_15d(weights) / 10.0

    def all_components_populated(self) -> bool:
        return (
            not self.problem.is_empty()
            and not self.method.is_empty()
            and not self.experiment.is_empty()
        )

    def summary(self) -> dict:
        return {
            "prsm_id": self.prsm_id,
            "depth": self.meta.depth,
            "action": self.meta.action_taken,
            "mean_15d": round(self.mean_15d(), 2),
            "problem": self.problem.text[:140],
            "method": self.method.text[:140],
            "experiment": self.experiment.text[:140],
            "memory": self.memory.snapshot(),
        }


def new_tripartite(topic: str, parent: TripartiteObject | None = None, action: str | None = None) -> TripartiteObject:
    """Construct a fresh TripartiteObject, carrying trajectory memory from parent."""
    if parent is None:
        obj = TripartiteObject(topic=topic)
        obj.meta.trajectory_path = [obj.prsm_id]
        return obj

    obj = TripartiteObject(
        topic=parent.topic or topic,
        problem=parent.problem.model_copy(deep=True),
        method=parent.method.model_copy(deep=True),
        experiment=parent.experiment.model_copy(deep=True),
        memory=parent.memory.model_copy(deep=True),
    )
    obj.meta.parent_id = parent.prsm_id
    obj.meta.depth = parent.meta.depth + 1
    obj.meta.trajectory_path = list(parent.meta.trajectory_path) + [obj.prsm_id]
    obj.meta.action_taken = action
    return obj
