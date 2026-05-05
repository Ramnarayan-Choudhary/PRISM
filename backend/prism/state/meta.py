"""MetaState — UCT bookkeeping and tree topology for a TripartiteObject node."""

from __future__ import annotations

from pydantic import BaseModel, Field


class MetaState(BaseModel):
    ucb_scores: dict[str, float] = Field(
        default_factory=dict,
        description="Per-child UCT values from the last selection pass (explainability).",
    )
    trajectory_path: list[str] = Field(
        default_factory=list,
        description="prsm_ids from root to this node (inclusive).",
    )
    depth: int = Field(default=0, ge=0)
    parent_id: str | None = Field(default=None)
    action_taken: str | None = Field(
        default=None,
        description="Action that produced this node from its parent.",
    )
