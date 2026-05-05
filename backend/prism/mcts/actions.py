"""Action set and trajectory-memory-aware action selection.

Actions (slide 12 step 3):
  - generate_method      [M] — only if method is empty
  - generate_experiment  [E] — only if experiment is empty
  - refine_problem       [P] — rewrite problem given feedback
  - refine_method        [M] — rewrite method given feedback
  - refine_experiment    [E] — rewrite experiment given feedback
  - retrieve_and_ground  — run S2 retrieval, then refine weakest component

Targeted expansion: if memory.problematic_aspects contains 'method.grounding',
prefer refine_method (or retrieve_and_ground if grounding is the issue).
"""

from __future__ import annotations

import random

from prism.state import TripartiteObject


ACTIONS: tuple[str, ...] = (
    "generate_method",
    "generate_experiment",
    "refine_problem",
    "refine_method",
    "refine_experiment",
    "retrieve_and_ground",
)


def valid_actions(state: TripartiteObject, max_action_count: int = 3) -> list[str]:
    """Return actions that are still applicable for this state."""
    out: list[str] = []
    if state.method.is_empty():
        out.append("generate_method")
    if not state.method.is_empty() and state.experiment.is_empty():
        out.append("generate_experiment")
    if state.all_components_populated():
        if not state.problem.is_empty():
            out.append("refine_problem")
        out.append("refine_method")
        out.append("refine_experiment")
        out.append("retrieve_and_ground")

    # Bound wasted compute per action type.
    return [a for a in out if state.memory.action_used(a) < max_action_count]


def choose_action(state: TripartiteObject, rng: random.Random | None = None) -> str | None:
    """Pick the most promising action from the valid set, trajectory-aware."""
    rng = rng or random.Random()
    options = valid_actions(state)
    if not options:
        return None

    # If components aren't populated yet, prefer completing the schema first.
    if "generate_method" in options:
        return "generate_method"
    if "generate_experiment" in options:
        return "generate_experiment"

    # Targeted refinement from trajectory memory (slide 10).
    for tag in reversed(state.memory.problematic_aspects):
        try:
            comp, dim = tag.split(".")
        except ValueError:
            continue
        if dim == "grounding" and "retrieve_and_ground" in options:
            return "retrieve_and_ground"
        candidate = f"refine_{comp}"
        if candidate in options:
            return candidate

    # Fall back to random pick weighted away from already-overused actions.
    def weight(a: str) -> float:
        used = state.memory.action_used(a)
        return 1.0 / (1.0 + used)

    weights = [weight(a) for a in options]
    total = sum(weights)
    pick = rng.random() * total
    acc = 0.0
    for a, w in zip(options, weights):
        acc += w
        if pick <= acc:
            return a
    return options[-1]
