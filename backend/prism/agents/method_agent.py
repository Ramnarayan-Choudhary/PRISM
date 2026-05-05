"""MethodAgent — bootstraps and refines the [M] component."""

from __future__ import annotations

from prism.agents.base import AgentResult, BaseAgent
from prism.state import TripartiteObject


class MethodAgent(BaseAgent):
    role = "method_agent"

    def generate(self, state: TripartiteObject, context: str = "") -> AgentResult:
        prompt = self.prompt("generate").format(
            topic=state.topic,
            problem_text=state.problem.text,
            problem_rationale=state.problem.rationale,
            context=context or "(no retrieved literature yet)",
        )
        return self._result(self._call_json(prompt, temperature=0.75))

    def refine(self, state: TripartiteObject) -> AgentResult:
        prompt = self.prompt("refine").format(
            problem_text=state.problem.text,
            current_text=state.method.text,
            current_rationale=state.method.rationale,
            low_feedback=self._format_low_feedback(state.method),
            memory=self._format_memory(state),
        )
        return self._result(self._call_json(prompt, temperature=0.6))
