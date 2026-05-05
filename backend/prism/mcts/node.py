"""PRISMNode — an MCTS node wrapping a TripartiteObject.

Adapted from IRIS src/mcts/node.py:125-280 (MCTSNode).
"""

from __future__ import annotations

from typing import Iterable

from prism.state import TripartiteObject


class PRISMNode:
    __slots__ = (
        "state",
        "parent",
        "children",
        "visits",
        "total_reward",
        "expanded_actions",
    )

    def __init__(
        self,
        state: TripartiteObject,
        parent: "PRISMNode | None" = None,
    ) -> None:
        self.state = state
        self.parent = parent
        self.children: list[PRISMNode] = []
        self.visits: int = 0
        self.total_reward: float = 0.0
        self.expanded_actions: set[str] = set()

    # ---------- Derived properties ----------

    @property
    def prsm_id(self) -> str:
        return self.state.prsm_id

    @property
    def depth(self) -> int:
        return self.state.meta.depth

    @property
    def mean_reward(self) -> float:
        return self.total_reward / self.visits if self.visits else 0.0

    @property
    def action_taken(self) -> str | None:
        return self.state.meta.action_taken

    # ---------- Tree ops ----------

    def add_child(self, child_state: TripartiteObject) -> "PRISMNode":
        child = PRISMNode(child_state, parent=self)
        self.children.append(child)
        return child

    def is_leaf(self) -> bool:
        return not self.children

    def update(self, reward: float) -> None:
        self.visits += 1
        self.total_reward += reward

    # ---------- Serialisation ----------

    def to_dict(self) -> dict:
        return {
            "prsm_id": self.prsm_id,
            "depth": self.depth,
            "visits": self.visits,
            "mean_reward": round(self.mean_reward, 4),
            "action": self.action_taken,
            "state": self.state.model_dump(),
            "children": [c.to_dict() for c in self.children],
        }

    def walk(self) -> Iterable["PRISMNode"]:
        yield self
        for c in self.children:
            yield from c.walk()

    def best_leaf(self) -> "PRISMNode":
        """Return the descendant with the highest mean_15d."""
        best = self
        best_score = self.state.mean_15d()
        for n in self.walk():
            s = n.state.mean_15d()
            if s > best_score:
                best = n
                best_score = s
        return best
