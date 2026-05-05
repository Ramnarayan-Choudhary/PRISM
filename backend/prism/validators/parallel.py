"""15-way ThreadPoolExecutor — slide 11 implemented literally.

evaluate_15d writes scores + feedback back into the TripartiteObject and
pushes low-scoring (component, dim) tags into the trajectory memory.
"""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass

from prism.llm.client import LLMClient, get_client
from prism.state import TripartiteObject
from prism.utils.logger import get_logger
from prism.validators.dimensions import JOBS
from prism.validators.single import ValidationResult, validate_one

log = get_logger()

LOW_SCORE_THRESHOLD = 6


@dataclass
class ValidationReport:
    results: list[ValidationResult]
    mean_15d: float
    low_dims: list[tuple[str, str]]  # (component, dimension)

    def as_matrix(self) -> dict[str, dict[str, int]]:
        out: dict[str, dict[str, int]] = {}
        for r in self.results:
            out.setdefault(r.component, {})[r.dimension] = r.score
        return out


def evaluate_15d(
    state: TripartiteObject,
    client: LLMClient | None = None,
    max_workers: int = 15,
) -> ValidationReport:
    client = client or get_client()
    results: list[ValidationResult] = []

    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = {
            pool.submit(validate_one, state, comp, dim, client): (comp, dim)
            for comp, dim in JOBS
        }
        for fut in as_completed(futures):
            comp, dim = futures[fut]
            try:
                results.append(fut.result())
            except Exception as exc:  # noqa: BLE001
                log.warning(f"validator({comp},{dim}) failed: {exc}")
                results.append(ValidationResult(comp, dim, 0, f"error: {exc}"))

    # Write back into state.
    for r in results:
        target = state.component(r.component)
        target.scores[r.dimension] = r.score
        target.feedback[r.dimension] = r.feedback

    low_dims: list[tuple[str, str]] = []
    for r in results:
        if 0 < r.score < LOW_SCORE_THRESHOLD:
            state.memory.record_problem(r.component, r.dimension)
            low_dims.append((r.component, r.dimension))

    mean_val = state.mean_15d()
    return ValidationReport(results=results, mean_15d=mean_val, low_dims=low_dims)
