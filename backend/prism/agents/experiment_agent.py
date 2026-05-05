"""ExperimentAgent — bootstraps and refines the [E] component."""

from __future__ import annotations

from prism.agents.base import AgentResult, BaseAgent
from prism.state import TripartiteObject


class ExperimentAgent(BaseAgent):
    role = "experiment_agent"

    def generate(self, state: TripartiteObject) -> AgentResult:
        prompt = self.prompt("generate").format(
            problem_text=state.problem.text,
            method_text=state.method.text,
        )
        return self._result(self._call_json(prompt, temperature=0.75))

    def refine(self, state: TripartiteObject) -> AgentResult:
        prompt = self.prompt("refine").format(
            problem_text=state.problem.text,
            method_text=state.method.text,
            current_text=state.experiment.text,
            current_rationale=state.experiment.rationale,
            low_feedback=self._format_low_feedback(state.experiment),
            memory=self._format_memory(state),
        )
        return self._result(self._call_json(prompt, temperature=0.6))
