"""Shared pytest fixtures — most tests stub out the LLM client."""

from __future__ import annotations

import json
import random
from typing import Iterable

import pytest

from prism.llm.client import LLMClient, LLMMessage
from prism.state import ComponentState, DIMENSIONS, TripartiteObject


class FakeLLM(LLMClient):
    """In-memory LLM stub. Returns scripted JSON for each call."""

    def __init__(self) -> None:
        # Skip super().__init__ so we never touch OPENAI_API_KEY.
        self.model = "fake"
        self.calls: list[dict] = []
        self._rng = random.Random(0)
        self.next_scores: dict[str, int] = {}
        self.validator_latency = 0.0

    def chat(self, messages, *, temperature: float = 0.7, max_tokens: int = 1500, json_mode: bool = False) -> str:
        text = "\n".join(
            (m.to_dict()["content"] if isinstance(m, LLMMessage) else m["content"])
            for m in messages
        )
        self.calls.append({"text": text, "temp": temperature, "json": json_mode})
        return self._scripted(text)

    def chat_json(self, messages, *, temperature: float = 0.3, max_tokens: int = 1500, default=None) -> dict:
        if self.validator_latency:
            import time
            time.sleep(self.validator_latency)
        return json.loads(self.chat(messages, temperature=temperature, max_tokens=max_tokens, json_mode=True))

    def _scripted(self, prompt: str) -> str:
        if "You are evaluating component:" in prompt:
            # validator call — extract dim from prompt
            dim = next(
                (d for d in DIMENSIONS if f"dimension: {d}" in prompt.lower() or f"'{d}'" in prompt.lower()),
                "clarity",
            )
            score = self.next_scores.get(dim, self._rng.randint(5, 9))
            return json.dumps({"score": score, "feedback": f"fake feedback for {dim}"})
        if "Return JSON with EXACTLY these keys" in prompt and '"query"' in prompt:
            return json.dumps({"query": "toy research query " + str(len(self.calls))})
        # agent generate/refine
        return json.dumps(
            {
                "text": f"TEXT#{len(self.calls)}: stubbed component output.",
                "rationale": "Stubbed rationale.",
            }
        )


@pytest.fixture
def fake_llm(monkeypatch) -> FakeLLM:
    fake = FakeLLM()

    # Monkey-patch get_client so every module sees the fake instance.
    from prism.llm import client as client_mod

    monkeypatch.setattr(client_mod, "_CLIENT_SINGLETON", fake)
    monkeypatch.setattr(client_mod, "get_client", lambda: fake)

    # Also patch the re-exports used inside agents/validators.
    import prism.agents.base as agents_base
    import prism.validators.single as validators_single

    monkeypatch.setattr(agents_base, "get_client", lambda: fake)
    monkeypatch.setattr(validators_single, "get_client", lambda: fake)
    return fake


@pytest.fixture
def sample_state() -> TripartiteObject:
    obj = TripartiteObject(topic="test topic")
    obj.problem = ComponentState(text="A clear problem.", rationale="Because.")
    obj.method = ComponentState(text="A method.", rationale="Because.")
    obj.experiment = ComponentState(text="An experiment.", rationale="Because.")
    return obj
