"""PRISM MCTS — 5-step loop from slide 12.

  Step 1: Initialization     — root TripartiteObject seeded from topic
  Step 2: Selection          — UCT on 15D-weighted reward
  Step 3: Expansion          — targeted action from trajectory memory
  Step 4: Evaluation         — 15 parallel validators (ThreadPoolExecutor)
  Step 5: Backpropagation    — schema-locked granular reward up the path
"""

from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Callable

from prism.agents import (
    ExperimentAgent,
    MethodAgent,
    ProblemAgent,
    RetrievalAgent,
)
from prism.mcts.actions import choose_action
from prism.mcts.node import PRISMNode
from prism.mcts.uct import select_best_child
from prism.state import TripartiteObject, new_tripartite
from prism.utils.logger import EventLogger, get_logger
from prism.validators import evaluate_15d

log = get_logger()


@dataclass
class MCTSConfig:
    n_rollouts: int = 4
    max_depth: int = 3
    c_uct: float = 1.414
    discount_factor: float = 0.9
    max_action_count: int = 3
    seed: int | None = None
    weights: dict[str, float] = field(default_factory=dict)


EventCallback = Callable[[str, dict], None]


class MCTS:
    def __init__(
        self,
        config: MCTSConfig | None = None,
        event_logger: EventLogger | None = None,
    ) -> None:
        self.cfg = config or MCTSConfig()
        self.rng = random.Random(self.cfg.seed)
        self.events = event_logger
        self.problem_agent = ProblemAgent()
        self.method_agent = MethodAgent()
        self.experiment_agent = ExperimentAgent()
        self.retrieval_agent = RetrievalAgent()

    # ---------- Event emission ----------

    def _emit(self, kind: str, payload: dict, step: int | None = None) -> None:
        if self.events is not None:
            self.events.emit(kind, payload, step=step)
        else:
            log.info(f"[{kind}] {payload}")

    # ---------- Step 1: Initialisation ----------

    def initialise(self, topic: str) -> PRISMNode:
        root_state = new_tripartite(topic=topic)
        self._emit("init.start", {"topic": topic}, step=1)

        result = self.problem_agent.generate(topic)
        root_state.problem.text = result.text
        root_state.problem.rationale = result.rationale
        root_state.memory.record_action("init")

        report = evaluate_15d(root_state)
        root = PRISMNode(state=root_state)
        reward = root_state.reward(self.cfg.weights or None)
        root.update(reward)
        self._emit(
            "init.complete",
            {
                "prsm_id": root_state.prsm_id,
                "mean_15d": report.mean_15d,
                "problem_text": root_state.problem.text,
            },
            step=1,
        )
        return root

    # ---------- Main loop ----------

    def run(self, topic: str) -> PRISMNode:
        root = self.initialise(topic)

        for i in range(self.cfg.n_rollouts):
            self._emit("rollout.start", {"rollout": i + 1, "of": self.cfg.n_rollouts})
            try:
                path = self._select(root)
                leaf = path[-1]
                if leaf.depth >= self.cfg.max_depth:
                    reward = leaf.state.reward(self.cfg.weights or None)
                    self._backpropagate(path, reward)
                    self._emit("rollout.terminal", {"rollout": i + 1, "depth": leaf.depth})
                    continue

                new_node = self._expand(leaf)
                if new_node is None:
                    reward = leaf.state.reward(self.cfg.weights or None)
                    self._backpropagate(path, reward)
                    self._emit("rollout.noexpand", {"rollout": i + 1})
                    continue

                reward = self._evaluate(new_node)
                self._backpropagate(path + [new_node], reward)
                self._emit(
                    "rollout.complete",
                    {
                        "rollout": i + 1,
                        "prsm_id": new_node.prsm_id,
                        "action": new_node.action_taken,
                        "reward": reward,
                        "mean_15d": new_node.state.mean_15d(),
                    },
                )
            except Exception as exc:  # noqa: BLE001
                log.exception("rollout failed")
                self._emit("rollout.error", {"rollout": i + 1, "error": str(exc)})

        return root

    # ---------- Step 2: Selection ----------

    def _select(self, root: PRISMNode) -> list[PRISMNode]:
        path = [root]
        node = root
        while node.children and node.depth < self.cfg.max_depth:
            child = select_best_child(node, c=self.cfg.c_uct)
            self._emit(
                "select",
                {"from": node.prsm_id, "to": child.prsm_id, "uct": node.state.meta.ucb_scores},
                step=2,
            )
            path.append(child)
            node = child
        return path

    # ---------- Step 3: Expansion ----------

    def _expand(self, node: PRISMNode) -> PRISMNode | None:
        action = choose_action(node.state, rng=self.rng)
        if action is None:
            return None
        self._emit("expand.action", {"prsm_id": node.prsm_id, "action": action}, step=3)

        new_state = new_tripartite(node.state.topic, parent=node.state, action=action)
        new_state.memory.record_action(action)

        if action == "generate_method":
            result = self.method_agent.generate(new_state)
            new_state.method.text = result.text
            new_state.method.rationale = result.rationale
        elif action == "generate_experiment":
            result = self.experiment_agent.generate(new_state)
            new_state.experiment.text = result.text
            new_state.experiment.rationale = result.rationale
        elif action == "refine_problem":
            result = self.problem_agent.refine(new_state)
            new_state.problem.text = result.text
            new_state.problem.rationale = result.rationale
        elif action == "refine_method":
            result = self.method_agent.refine(new_state)
            new_state.method.text = result.text
            new_state.method.rationale = result.rationale
        elif action == "refine_experiment":
            result = self.experiment_agent.refine(new_state)
            new_state.experiment.text = result.text
            new_state.experiment.rationale = result.rationale
        elif action == "retrieve_and_ground":
            query, papers = self.retrieval_agent.retrieve(new_state)
            context = self.retrieval_agent.format_context(papers)
            # Refine whichever component has the lowest grounding score.
            target = min(
                ("problem", "method", "experiment"),
                key=lambda c: new_state.component(c).scores.get("grounding", 0),
            )
            if target == "problem":
                refined = self.problem_agent.refine(new_state)
                new_state.problem.text = refined.text
                new_state.problem.rationale = refined.rationale + f"\n[grounding:{query}] {context[:300]}"
            elif target == "method":
                refined = self.method_agent.generate(new_state, context=context)
                new_state.method.text = refined.text
                new_state.method.rationale = refined.rationale + f"\n[grounding:{query}]"
            else:
                refined = self.experiment_agent.refine(new_state)
                new_state.experiment.text = refined.text
                new_state.experiment.rationale = refined.rationale + f"\n[grounding:{query}]"
        else:
            log.warning(f"unknown action {action}")
            return None

        node.expanded_actions.add(action)
        child = node.add_child(new_state)
        return child

    # ---------- Step 4: Evaluation ----------

    def _evaluate(self, node: PRISMNode) -> float:
        self._emit("evaluate.start", {"prsm_id": node.prsm_id}, step=4)
        report = evaluate_15d(node.state)
        reward = node.state.reward(self.cfg.weights or None)
        self._emit(
            "evaluate.complete",
            {
                "prsm_id": node.prsm_id,
                "mean_15d": report.mean_15d,
                "reward": reward,
                "matrix": report.as_matrix(),
                "low_dims": report.low_dims,
            },
            step=4,
        )
        return reward

    # ---------- Step 5: Backpropagation ----------

    def _backpropagate(self, path: list[PRISMNode], reward: float) -> None:
        r = reward
        for node in reversed(path):
            node.update(r)
            r *= self.cfg.discount_factor
        self._emit(
            "backprop",
            {"length": len(path), "reward": reward, "leaf": path[-1].prsm_id},
            step=5,
        )
