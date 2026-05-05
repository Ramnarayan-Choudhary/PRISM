"""PRISM MCTS Node — state is a Tripartite Object {P, M, E}."""
from __future__ import annotations

import copy
import math
import uuid
from datetime import datetime, timezone
from typing import Optional


def _empty_component() -> dict:
    return {"text": "", "rationale": "", "scores": {}, "feedback": {},
            "references": [], "key_challenges": [], "technical_steps": [],
            "baselines": [], "datasets": [], "metrics": [], "ablations": []}


def _empty_memory() -> dict:
    return {"last_query": None, "problematic_aspects": [], "action_count": {}, "trajectory_path": []}


def new_state(research_goal: str = "") -> dict:
    return {
        "prsm_id": str(uuid.uuid4()),
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "research_goal": research_goal,
        "problem": _empty_component(),
        "method": _empty_component(),
        "experiment": _empty_component(),
        "memory": _empty_memory(),
        "meta": {"uct_scores": {}, "trajectory_path": [], "depth": 0, "parent_id": None},
        "depth": 0,
    }


def clone_state(s: dict, depth_delta: int = 1) -> dict:
    c = copy.deepcopy(s)
    c["prsm_id"] = str(uuid.uuid4())
    c["timestamp"] = datetime.now(timezone.utc).isoformat()
    c["depth"] = s["depth"] + depth_delta
    c.setdefault("meta", {})["parent_id"] = s.get("prsm_id")
    c["meta"]["depth"] = c["depth"]
    return c


def mean_score(state: dict) -> float:
    scores = []
    for comp in ("problem", "method", "experiment"):
        scores.extend(state.get(comp, {}).get("scores", {}).values())
    return sum(scores) / len(scores) if scores else 0.0


class MCTSNode:
    ACTIONS = [
        "generate_method",
        "generate_experiment",
        "refine_problem",
        "refine_method",
        "refine_experiment",
        "retrieve_and_ground",
    ]

    def __init__(
        self,
        state: dict,
        action: Optional[str] = None,
        parent: Optional["MCTSNode"] = None,
    ):
        self.id = str(uuid.uuid4())[:8]
        self.state = state
        self.action = action
        self.parent = parent
        self.children: list["MCTSNode"] = []
        self.visits: int = 0
        self.value: float = 0.0

    # ── tree helpers ────────────────────────────────────────────────────────

    def add_child(self, state: dict, action: str) -> "MCTSNode":
        child = MCTSNode(state=state, action=action, parent=self)
        self.children.append(child)
        return child

    def update(self, reward: float, discount: float = 0.9) -> None:
        self.visits += 1
        self.value += (reward - self.value) / self.visits

    def ucb(self, c: float = 1.414) -> float:
        if self.visits == 0:
            return float("inf")
        if not self.parent or self.parent.visits == 0:
            return self.value
        return self.value + c * math.sqrt(
            math.log(self.parent.visits) / self.visits
        )

    def best_child(self, c: float = 1.414) -> "MCTSNode":
        return max(self.children, key=lambda n: n.ucb(c))

    def is_terminal(self, max_depth: int) -> bool:
        return self.state["depth"] >= max_depth

    def best_leaf(self) -> "MCTSNode":
        """Walk the tree and return the node with the highest mean score."""
        best = self
        best_s = mean_score(self.state)
        stack = list(self.children)
        while stack:
            node = stack.pop()
            s = mean_score(node.state)
            if s > best_s:
                best = node
                best_s = s
            stack.extend(node.children)
        return best

    # ── serialisation ────────────────────────────────────────────────────────

    def to_json(self) -> dict:
        # Per-component UCT scores for the meta field (PPT slide 8)
        uct_scores = {}
        for comp in ("problem", "method", "experiment"):
            scores = self.state.get(comp, {}).get("scores", {})
            if scores:
                uct_scores[comp] = round(sum(scores.values()) / len(scores), 2)

        meta = dict(self.state.get("meta", {}))
        meta["uct_scores"] = uct_scores

        return {
            "id": self.id,
            "prsm_id": self.state.get("prsm_id", self.id),
            "timestamp": self.state.get("timestamp", ""),
            "action": self.action,
            "visits": self.visits,
            "value": round(self.value, 3),
            "mean_score": round(mean_score(self.state), 2),
            "depth": self.state["depth"],
            "meta": meta,
            "state": {
                "research_goal": self.state.get("research_goal", ""),
                "problem": self.state.get("problem", {}),
                "method": self.state.get("method", {}),
                "experiment": self.state.get("experiment", {}),
                "memory": self.state.get("memory", {}),
            },
            "children": [c.to_json() for c in self.children],
        }
