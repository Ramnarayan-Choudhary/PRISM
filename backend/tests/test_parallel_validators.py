"""Slide 11 literal assertion: 15 calls should actually run in parallel."""

from __future__ import annotations

import time

from prism.validators import evaluate_15d


def test_fifteen_parallel_calls_faster_than_serial(fake_llm, sample_state):
    fake_llm.validator_latency = 0.1  # 100ms per call
    start = time.perf_counter()
    report = evaluate_15d(sample_state)
    elapsed = time.perf_counter() - start

    # 15 serial calls = 1.5s. Parallel w/ 15 workers should finish well under that.
    assert elapsed < 0.8, f"parallel runtime {elapsed:.2f}s — not parallelised"
    assert len(report.results) == 15
    assert all(0 <= r.score <= 10 for r in report.results)


def test_scores_are_written_back(fake_llm, sample_state):
    fake_llm.next_scores = {"novelty": 9, "feasibility": 4, "grounding": 3}
    evaluate_15d(sample_state)
    assert sample_state.problem.scores["novelty"] == 9
    assert sample_state.method.scores["feasibility"] == 4
    assert sample_state.experiment.scores["grounding"] == 3


def test_low_dims_pushed_to_memory(fake_llm, sample_state):
    fake_llm.next_scores = {d: 3 for d in ("novelty", "feasibility", "clarity", "grounding", "impact")}
    evaluate_15d(sample_state)
    # Every dim across every component should be under threshold — memory caps at 8
    assert 1 <= len(sample_state.memory.problematic_aspects) <= 8


def test_empty_component_returns_zero(fake_llm, sample_state):
    sample_state.method.text = ""
    report = evaluate_15d(sample_state)
    method_results = [r for r in report.results if r.component == "method"]
    assert all(r.score == 0 for r in method_results)
