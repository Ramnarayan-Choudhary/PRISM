"""PRISM MCTS — 5-step loop from the PPT (slide 12)."""
from __future__ import annotations

import os
import random
import requests
from typing import Callable, Optional

from src.agents.problem import ProblemAgent
from src.agents.method import MethodAgent
from src.agents.experiment import ExperimentAgent
from src.mcts.node import MCTSNode, clone_state, mean_score, new_state
from src.validators.parallel import evaluate_15d, mean_15d

ACTIONS = ["generate_method", "generate_experiment",
           "refine_problem", "refine_method", "refine_experiment",
           "retrieve_and_ground"]


class MCTS:
    def __init__(
        self,
        n_rollouts: int = 4,
        max_depth: int = 3,
        c_uct: float = 1.414,
        discount: float = 0.9,
        max_action_count: int = 3,
    ):
        self.n_rollouts = n_rollouts
        self.max_depth = max_depth
        self.c_uct = c_uct
        self.discount = discount
        self.max_action_count = max_action_count
        self.problem_agent = ProblemAgent()
        self.method_agent = MethodAgent()
        self.experiment_agent = ExperimentAgent()

    # ─── public entry point ───────────────────────────────────────────────

    def run(self, topic: str, emit: Callable[[str, dict], None] | None = None) -> MCTSNode:
        """Run full MCTS from topic. emit(event, data) called after each step."""
        self._emit = emit or (lambda e, d: None)

        # Step 1: Init root
        self._emit("mcts_event", {"kind": "init.start", "topic": topic})
        root_state = new_state(research_goal=topic)
        p = self.problem_agent.generate(topic)
        root_state["problem"]["text"] = p.get("problem_text", "")
        root_state["problem"]["rationale"] = p.get("problem_rationale", "")
        root = MCTSNode(state=root_state)
        evaluate_15d(root.state)
        root.update(mean_15d(root.state) / 10.0)
        self._emit("mcts_event", {"kind": "init.complete", "node": root.to_json()})

        for rollout in range(self.n_rollouts):
            self._emit("mcts_event", {"kind": "rollout.start", "rollout": rollout})
            try:
                self._rollout(root, rollout)
                self._emit("mcts_event", {"kind": "rollout.complete", "rollout": rollout, "tree": root.to_json()})
            except Exception as exc:
                self._emit("mcts_event", {"kind": "rollout.error", "rollout": rollout, "error": str(exc)})

        self._emit("mcts_event", {"kind": "quest.complete", "tree": root.to_json()})
        return root

    def _rollout(self, root: MCTSNode, rollout_id: int) -> None:
        # Step 2: Select
        node = self._select(root)
        self._emit("mcts_event", {"kind": "select", "node_id": node.id, "depth": node.state["depth"]})

        if node.is_terminal(self.max_depth):
            self._emit("mcts_event", {"kind": "rollout.terminal", "node_id": node.id})
            return

        # Step 3: Expand
        action = self._choose_action(node)
        self._emit("mcts_event", {"kind": "expand.action", "node_id": node.id, "action": action})
        child_state = self._execute_action(node.state, action)
        child = node.add_child(child_state, action)

        # Step 4: Evaluate
        self._emit("mcts_event", {"kind": "evaluate.start", "node_id": child.id})
        evaluate_15d(child.state)
        reward = mean_15d(child.state) / 10.0
        self._emit("mcts_event", {
            "kind": "evaluate.complete",
            "node_id": child.id,
            "mean_15d": round(mean_15d(child.state), 2),
            "node": child.to_json(),
        })

        # Step 5: Backprop
        self._backpropagate(child, reward)
        self._emit("mcts_event", {"kind": "backprop", "node_id": child.id, "reward": round(reward, 3)})

    # ─── Step 2: Selection ────────────────────────────────────────────────

    def _select(self, node: MCTSNode) -> MCTSNode:
        while node.children:
            unexplored = [c for c in node.children if c.visits == 0]
            if unexplored:
                return random.choice(unexplored)
            node = node.best_child(self.c_uct)
        return node

    # ─── Step 3: Action choice ────────────────────────────────────────────

    def _choose_action(self, node: MCTSNode) -> str:
        state = node.state
        # Complete the tripartite schema first
        if not state["method"]["text"]:
            return "generate_method"
        if not state["experiment"]["text"]:
            return "generate_experiment"
        # Target problematic aspects from memory
        problems = state["memory"].get("problematic_aspects", [])
        if problems:
            latest = problems[-1]
            comp = latest.split(":")[0]
            action = f"refine_{comp}"
            if action in ACTIONS:
                ac = state["memory"].get("action_count", {})
                if ac.get(action, 0) < self.max_action_count:
                    return action
        # Weighted random inversely proportional to action count
        ac = state["memory"].get("action_count", {})
        candidates = ["refine_problem", "refine_method", "refine_experiment", "retrieve_and_ground"]
        weights = [1.0 / (1 + ac.get(a, 0)) for a in candidates]
        return random.choices(candidates, weights=weights)[0]

    # ─── Step 3: Action execution ─────────────────────────────────────────

    def _execute_action(self, state: dict, action: str) -> dict:
        child = clone_state(state)
        mem = child["memory"]
        mem["action_count"][action] = mem["action_count"].get(action, 0) + 1

        low_dims = self._low_dims(state)

        if action == "generate_method":
            r = self.method_agent.generate(child)
            child["method"]["text"] = r.get("method_text", "")
            child["method"]["rationale"] = r.get("method_rationale", "")
            child["method"]["technical_steps"] = r.get("technical_steps", [])
            child["method"]["baselines"] = r.get("baselines", [])
            child["method"]["references"] = r.get("references", [])

        elif action == "generate_experiment":
            r = self.experiment_agent.generate(child)
            child["experiment"]["text"] = r.get("experiment_text", "")
            child["experiment"]["rationale"] = r.get("experiment_rationale", "")
            child["experiment"]["datasets"] = r.get("datasets", [])
            child["experiment"]["metrics"] = r.get("metrics", [])
            child["experiment"]["ablations"] = r.get("ablations", [])
            child["experiment"]["references"] = r.get("references", [])

        elif action == "refine_problem":
            fb = self._build_feedback(state["problem"], low_dims.get("problem"))
            r = self.problem_agent.refine(child, fb)
            child["problem"]["text"] = r.get("problem_text", child["problem"]["text"])
            child["problem"]["rationale"] = r.get("problem_rationale", child["problem"]["rationale"])
            child["problem"]["key_challenges"] = r.get("key_challenges", child["problem"].get("key_challenges", []))
            if r.get("references"):
                child["problem"]["references"] = r["references"]

        elif action == "refine_method":
            fb = self._build_feedback(state["method"], low_dims.get("method"))
            r = self.method_agent.refine(child, fb)
            child["method"]["text"] = r.get("method_text", child["method"]["text"])
            child["method"]["rationale"] = r.get("method_rationale", child["method"]["rationale"])
            child["method"]["technical_steps"] = r.get("technical_steps", child["method"].get("technical_steps", []))
            child["method"]["baselines"] = r.get("baselines", child["method"].get("baselines", []))
            if r.get("references"):
                child["method"]["references"] = r["references"]

        elif action == "refine_experiment":
            fb = self._build_feedback(state["experiment"], low_dims.get("experiment"))
            r = self.experiment_agent.refine(child, fb)
            child["experiment"]["text"] = r.get("experiment_text", child["experiment"]["text"])
            child["experiment"]["rationale"] = r.get("experiment_rationale", child["experiment"]["rationale"])
            child["experiment"]["datasets"] = r.get("datasets", child["experiment"].get("datasets", []))
            child["experiment"]["metrics"] = r.get("metrics", child["experiment"].get("metrics", []))
            child["experiment"]["ablations"] = r.get("ablations", child["experiment"].get("ablations", []))
            if r.get("references"):
                child["experiment"]["references"] = r["references"]

        elif action == "retrieve_and_ground":
            self._retrieve_and_ground(child)

        return child

    def _build_feedback(self, comp: dict, low_dim_list: list | None) -> dict:
        """Build feedback dict from a component's stored feedback, targeting low dims."""
        dims = low_dim_list or list(comp.get("scores", {}).keys())
        return {
            d: {"score": comp.get("scores", {}).get(d, 5),
                "feedback": comp.get("feedback", {}).get(d, "")}
            for d in dims
        }

    def _low_dims(self, state: dict) -> dict[str, list[str]]:
        """Return dims scoring ≤ 2 per component."""
        result: dict[str, list[str]] = {}
        for comp in ("problem", "method", "experiment"):
            low = [d for d, s in state[comp].get("scores", {}).items() if s <= 5]
            if low:
                result[comp] = low
        return result

    def _retrieve_and_ground(self, state: dict) -> None:
        """Fetch Semantic Scholar papers and inject as real references into all components."""
        problem_text = state["problem"]["text"]
        # Build a focused query from the problem text
        query = " ".join(problem_text.split()[:20])
        mem = state["memory"]
        # Trajectory memory: avoid duplicate queries (Markov fix from PPT slide 10)
        if mem.get("last_query") == query:
            challenges = state["problem"].get("key_challenges", [])
            query = (challenges[0] if challenges else query + " methods benchmarks")
        mem["last_query"] = query

        try:
            api_key = os.getenv("SEMANTIC_SCHOLAR_API_KEY", "")
            headers = {"x-api-key": api_key} if api_key else {}
            resp = requests.get(
                "https://api.semanticscholar.org/graph/v1/paper/search",
                params={
                    "query": query,
                    "limit": 6,
                    "fields": "title,abstract,authors,year,citationCount",
                },
                headers=headers, timeout=20,
            )
            papers = resp.json().get("data", [])
        except Exception:
            papers = []

        if not papers:
            return

        # Build structured references from real papers
        new_refs = []
        for p in papers:
            if not p.get("title"):
                continue
            authors = p.get("authors", [])
            first_author = authors[0].get("name", "").split()[-1] if authors else "Unknown"
            year = p.get("year") or "n.d."
            title = p.get("title", "")
            abstract = p.get("abstract", "")[:300]
            new_refs.append({
                "citation": f"{first_author} et al. ({year}) - {title}",
                "relevance": abstract[:150] if abstract else "Retrieved from Semantic Scholar",
                "citation_count": p.get("citationCount", 0),
            })

        # Merge into problem references (deduplicate by title)
        existing = {r.get("citation", ""): r for r in state["problem"].get("references", [])}
        for r in new_refs:
            existing[r["citation"]] = r
        state["problem"]["references"] = list(existing.values())

        # Append grounding note to rationale
        titles = "; ".join(r["citation"].split(" - ")[1][:60] for r in new_refs[:3] if " - " in r["citation"])
        state["problem"]["rationale"] += (
            f"\n\n[Retrieved literature grounds this problem in: {titles}]"
        )

    # ─── Step 5: Backprop ─────────────────────────────────────────────────

    def _backpropagate(self, node: MCTSNode, reward: float) -> None:
        # Build trajectory path from root to this node
        path = []
        cur = node
        while cur is not None:
            path.append(cur.id)
            cur = cur.parent
        path.reverse()
        node.state["memory"]["trajectory_path"] = path

        current = node
        r = reward
        while current is not None:
            current.update(r)
            r *= self.discount
            current = current.parent
