"""UCT selection — IRIS _uct_select adapted to PRISMNode.

Adapted from IRIS src/mcts/tree.py:178-192.
"""

from __future__ import annotations

import math

from prism.mcts.node import PRISMNode


def uct_score(node: PRISMNode, parent_visits: int, c: float) -> float:
    if node.visits == 0:
        return float("inf")
    exploitation = node.mean_reward
    exploration = c * math.sqrt(math.log(max(parent_visits, 1)) / node.visits)
    return exploitation + exploration


def select_best_child(parent: PRISMNode, c: float = 1.414) -> PRISMNode:
    if not parent.children:
        raise ValueError("cannot select child from leaf node")
    best, best_val = parent.children[0], -float("inf")
    scores: dict[str, float] = {}
    for child in parent.children:
        v = uct_score(child, parent.visits, c)
        scores[child.prsm_id] = v
        if v > best_val:
            best_val = v
            best = child
    # Store UCT snapshot on parent for explainability (slide 8 meta.ucb_scores).
    parent.state.meta.ucb_scores = {k: round(v, 4) for k, v in scores.items()}
    return best
