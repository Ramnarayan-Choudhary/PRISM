"""15D parallel validator — 5 dims × 3 components via ThreadPoolExecutor."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor, as_completed

from src.agents.base import BaseAgent

DIMS = ["novelty", "feasibility", "clarity", "grounding", "impact"]
COMPONENTS = ["problem", "method", "experiment"]

# ── Per-component, per-dimension rubrics (ResearchAgent METRIC2DESCRIPTION style) ──────────
DIM_DEFS: dict[str, dict[str, str]] = {
    "problem": {
        "novelty": (
            "Evaluate NOVELTY of the problem formulation. "
            "Does it identify a genuinely unexplored gap rather than a well-known open problem? "
            "1 = trivially restatement of existing problems; "
            "5 = incremental but distinct angle; "
            "10 = identifies a genuinely novel, previously unstated research gap."
        ),
        "feasibility": (
            "Evaluate FEASIBILITY of investigating this problem. "
            "Can it realistically be studied with current data, compute, and methods? "
            "1 = problem is intractable or requires unavailable resources; "
            "5 = challenging but doable with significant effort; "
            "10 = clearly tractable with existing tools and publicly available data."
        ),
        "clarity": (
            "Evaluate CLARITY of the problem statement. "
            "Is the problem precisely defined, with clear scope and success criteria? "
            "1 = extremely vague, scope undefined, no measurable objective; "
            "5 = understandable but with ambiguous terms or missing scope bounds; "
            "10 = crystal clear — any researcher could independently know when it is solved."
        ),
        "grounding": (
            "Evaluate GROUNDING of the problem in existing literature. "
            "Is it anchored in real prior work with citations and empirical evidence? "
            "1 = no references, all claims unsubstantiated; "
            "5 = some named references but key claims lack support; "
            "10 = thoroughly grounded with specific citations, numbers, and benchmark results."
        ),
        "impact": (
            "Evaluate POTENTIAL IMPACT of solving this problem. "
            "Would a solution meaningfully advance science or practice? "
            "1 = minimal consequence — niche problem with little downstream effect; "
            "5 = moderate contribution to the field; "
            "10 = transformative — solving this would unlock major scientific or practical advances."
        ),
    },
    "method": {
        "novelty": (
            "Evaluate NOVELTY of the proposed method. "
            "Does it introduce a meaningfully new technical idea beyond existing approaches? "
            "1 = trivially applies an existing algorithm without modification; "
            "5 = combines existing ideas in a non-obvious way; "
            "10 = introduces a fundamentally new technique that could influence the field."
        ),
        "feasibility": (
            "Evaluate FEASIBILITY of implementing this method. "
            "Can it be built and run with available compute, data, and engineering effort? "
            "1 = requires resources unavailable to any known research group; "
            "5 = doable with significant engineering effort and moderate compute; "
            "10 = clearly implementable in ≤3 months by a skilled PhD student with standard hardware."
        ),
        "clarity": (
            "Evaluate CLARITY of the method description. "
            "Could a skilled researcher reproduce this method from the description alone? "
            "1 = too vague to implement — missing key architectural and training details; "
            "5 = high-level idea is clear but implementation details are underspecified; "
            "10 = complete, precise, pseudocode-level description that enables exact reproduction."
        ),
        "grounding": (
            "Evaluate GROUNDING of the method in prior literature. "
            "Are architectural choices, design decisions, and components cited from prior work? "
            "1 = no references, design choices unjustified; "
            "5 = some citations but core components lack grounding; "
            "10 = every component and design decision cites relevant prior work."
        ),
        "impact": (
            "Evaluate EXPECTED IMPACT of this method if it works as described. "
            "What does the field gain if this method succeeds? "
            "1 = marginal improvement over baselines with no generalization; "
            "5 = solid contribution, likely to be cited; "
            "10 = could become the new standard method — highly generalizable and impactful."
        ),
    },
    "experiment": {
        "novelty": (
            "Evaluate NOVELTY of the experimental design. "
            "Does it include analyses or evaluations not done in prior work? "
            "1 = standard benchmark evaluation with no new insight; "
            "5 = adds one or two non-standard analyses; "
            "10 = comprehensive evaluation including novel dimensions that provide new insights."
        ),
        "feasibility": (
            "Evaluate FEASIBILITY of running these experiments. "
            "Can they be completed within a reasonable time and compute budget? "
            "1 = requires compute unavailable to most labs or years of effort; "
            "5 = feasible with significant compute (>$10k GPU budget) and time; "
            "10 = reproducible on 2-4 GPUs in under 2 weeks at typical academic compute cost."
        ),
        "clarity": (
            "Evaluate CLARITY of the experimental protocol. "
            "Could another lab reproduce the experiment from this description? "
            "1 = missing critical details — hardware, hyperparameters, splits, seeds all absent; "
            "5 = main setup described but reproducibility details incomplete; "
            "10 = complete reproducibility — hardware, hyperparameters, seeds, splits all specified."
        ),
        "grounding": (
            "Evaluate GROUNDING of experimental choices in prior work. "
            "Are dataset choices, metrics, and protocols justified by citations? "
            "1 = no citation for any dataset, metric, or baseline choice; "
            "5 = some choices cited but others unjustified; "
            "10 = every dataset, metric, and protocol choice cites the relevant prior work."
        ),
        "impact": (
            "Evaluate IMPACT of the experimental results if successful. "
            "Would these results convince the field that the method works? "
            "1 = weak evaluation on toy benchmarks, unlikely to convince reviewers; "
            "5 = reasonable evaluation that would support acceptance; "
            "10 = comprehensive evaluation with ablations and analysis — would convince even skeptical reviewers."
        ),
    },
}


class _ValidatorAgent(BaseAgent):
    temperature = 0.2
    system_prompt = (
        "You are an expert scientific reviewer at NeurIPS, ICML, or ACL. "
        "You evaluate research components rigorously and consistently. "
        "Use the full 1-10 scale — do not cluster scores at 7-8. "
        "Return only valid JSON."
    )


_agent = _ValidatorAgent()


def _validate_one(component: str, text: str, rationale: str, dim: str, context: dict) -> dict:
    """Single LLM validation call. Returns {score (1-10), feedback}."""
    rubric = DIM_DEFS[component][dim]
    context_snippet = ""
    if context.get("problem") and component != "problem":
        context_snippet = f"\nResearch context: {context['problem']['text'][:400]}\n"

    prompt = f"""{rubric}

Component type: [{component.upper()}]
{context_snippet}
Text to evaluate:
{text}

Rationale provided:
{rationale or '(none)'}

Rate this {component} on {dim.upper()} using the 1-10 scale defined above.
Be precise and discriminating — use the full range. A score of 10 requires exceptional work.
A score of 5 is average. Scores below 5 indicate concrete problems that must be fixed.

Return JSON with EXACTLY these keys:
{{"score": <integer 1-10>, "feedback": "<2-3 specific sentences: what is strong, what is weak, and exactly what must be improved>"}}"""

    try:
        result = _agent.call_json([{"role": "user", "content": prompt}])
        score = int(result.get("score", 5))
        score = max(1, min(10, score))
        return {"score": score, "feedback": result.get("feedback", "")}
    except Exception:
        return {"score": 5, "feedback": "Evaluation could not be completed."}


def evaluate_15d(state: dict) -> dict[tuple[str, str], dict]:
    """Run up to 15 validator calls in parallel.

    Mutates state[component]["scores"] and state[component]["feedback"] in place.
    Appends low-scoring (comp:dim) pairs to state["memory"]["problematic_aspects"].
    Returns {(component, dim): {score, feedback}}.
    """
    jobs: list[tuple[str, str]] = []
    for comp in COMPONENTS:
        if state.get(comp, {}).get("text"):
            for dim in DIMS:
                jobs.append((comp, dim))

    if not jobs:
        return {}

    results: dict[tuple[str, str], dict] = {}
    with ThreadPoolExecutor(max_workers=15) as ex:
        future_map = {
            ex.submit(
                _validate_one,
                comp,
                state[comp]["text"],
                state[comp].get("rationale", ""),
                dim,
                state,
            ): (comp, dim)
            for comp, dim in jobs
        }
        for future in as_completed(future_map):
            key = future_map[future]
            try:
                results[key] = future.result()
            except Exception:
                results[key] = {"score": 5, "feedback": "Evaluation could not be completed."}

    # Write scores and feedback back to state
    for (comp, dim), res in results.items():
        state[comp].setdefault("scores", {})[dim] = res["score"]
        state[comp].setdefault("feedback", {})[dim] = res["feedback"]

    # Track low-scoring dimensions in trajectory memory (threshold: <= 5 on 1-10 scale)
    memory = state.setdefault("memory", {})
    problematic = memory.setdefault("problematic_aspects", [])
    for (comp, dim), res in results.items():
        label = f"{comp}:{dim}"
        if res["score"] <= 5 and label not in problematic:
            problematic.append(label)
    memory["problematic_aspects"] = problematic[-8:]  # bounded FIFO

    return results


def mean_15d(state: dict) -> float:
    """Weighted mean score across all populated 15D cells (1-10 scale)."""
    scores = []
    for comp in COMPONENTS:
        for v in state.get(comp, {}).get("scores", {}).values():
            scores.append(v)
    return sum(scores) / len(scores) if scores else 0.0
