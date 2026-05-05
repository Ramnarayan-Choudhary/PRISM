"""RetrievalAgent — Semantic Scholar search with Markov-compliant de-duplication.

Adapts IRIS tree.py:761-778 to operate on the Tripartite Object. The key fix
(slide 10): before firing a query, consult state.memory.last_query — if it's a
duplicate, mutate the query deterministically. This restores the Markov
property by forcing each retrieval to act on the full trajectory, not just
the current text.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

import requests

from prism.agents.base import BaseAgent
from prism.state import TripartiteObject
from prism.utils.logger import get_logger

log = get_logger()

_S2_URL = "https://api.semanticscholar.org/graph/v1/paper/search"


@dataclass
class RetrievedPaper:
    paper_id: str
    title: str
    abstract: str

    def to_snippet(self) -> str:
        return f"[{self.paper_id}] {self.title}\n{self.abstract.strip()[:500]}"


class RetrievalAgent(BaseAgent):
    role = "retrieval_agent"

    def __init__(self, client=None, max_papers: int = 5) -> None:
        super().__init__(client)
        self.max_papers = max_papers
        key = os.environ.get("SEMANTIC_SCHOLAR_API_KEY", "")
        self.headers = {"x-api-key": key} if key else {}

    # ---------- Query formation ----------

    def build_query(self, state: TripartiteObject) -> str:
        """Ask the LLM for a focused literature query."""
        prompt = self.prompt("query").format(
            problem_text=state.problem.text or "(empty)",
            method_text=state.method.text or "(empty)",
            experiment_text=state.experiment.text or "(empty)",
            last_query=state.memory.last_query or "(none)",
        )
        raw = self._call_json(prompt, temperature=0.5)
        query = str(raw.get("query", "")).strip()
        if not query:
            # Fallback: seed topic + weakest component keyword.
            query = (state.topic or "research").split("\n")[0][:80]
        return query

    def _dedupe(self, query: str, state: TripartiteObject) -> str:
        """Deterministic mutation when the query repeats — Markov fix."""
        if state.memory.is_duplicate_query(query):
            log.info("RetrievalAgent: duplicate query detected; mutating for diversity.")
            low_tags = state.memory.problematic_aspects[-2:]
            seed = " ".join(low_tags).replace(".", " ") if low_tags else "methodology"
            return f"{query} {seed}".strip()
        return query

    # ---------- S2 API ----------

    def _search(self, query: str) -> list[RetrievedPaper]:
        try:
            r = requests.get(
                _S2_URL,
                params={
                    "query": query,
                    "limit": self.max_papers,
                    "fields": "paperId,title,abstract",
                },
                headers=self.headers,
                timeout=15,
            )
            r.raise_for_status()
            data = r.json().get("data", []) or []
        except Exception as exc:  # noqa: BLE001
            log.warning(f"S2 search failed ({exc}); returning empty.")
            return []

        out: list[RetrievedPaper] = []
        for item in data:
            abstract = item.get("abstract") or ""
            if not abstract:
                continue
            out.append(
                RetrievedPaper(
                    paper_id=item.get("paperId") or "?",
                    title=item.get("title") or "(untitled)",
                    abstract=abstract,
                )
            )
        return out

    # ---------- Public ----------

    def retrieve(self, state: TripartiteObject) -> tuple[str, list[RetrievedPaper]]:
        query = self._dedupe(self.build_query(state), state)
        papers = self._search(query)
        state.memory.record_query(query)
        return query, papers

    @staticmethod
    def format_context(papers: list[RetrievedPaper]) -> str:
        if not papers:
            return "(no retrieved literature)"
        return "\n\n".join(p.to_snippet() for p in papers)
