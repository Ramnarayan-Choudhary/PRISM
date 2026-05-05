"""ProblemAgent — bootstraps and refines the [P] component of the Tripartite Object."""

from __future__ import annotations

from prism.agents.base import AgentResult, BaseAgent
from prism.state import TripartiteObject


class ProblemAgent(BaseAgent):
    role = "problem_agent"

    def generate(self, topic: str) -> AgentResult:
        prompt = self.prompt("generate").format(topic=topic)
        return self._result(self._call_json(prompt, temperature=0.75))

    def refine(self, state: TripartiteObject) -> AgentResult:
        prompt = self.prompt("refine").format(
            topic=state.topic,
            current_text=state.problem.text,
            current_rationale=state.problem.rationale,
            low_feedback=self._format_low_feedback(state.problem),
            memory=self._format_memory(state),
        )
        return self._result(self._call_json(prompt, temperature=0.6))
