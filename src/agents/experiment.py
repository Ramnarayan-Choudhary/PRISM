"""[E] Experiment Agent — generate and refine rigorous, reproducible experiment designs."""
from __future__ import annotations

from .base import BaseAgent


class ExperimentAgent(BaseAgent):
    temperature = 0.7
    _required_keys = ["experiment_text", "experiment_rationale", "datasets", "metrics", "ablations", "references"]
    system_prompt = """\
You are an experimental research scientist with extensive experience designing rigorous, reproducible
experiments for top-tier venues (NeurIPS, ICML, ACL, EMNLP, ICLR). Your experiments are statistically
sound, computationally practical, and produce results that definitively validate or refute hypotheses.
You always respond in valid JSON."""

    def generate(self, state: dict) -> dict:
        problem = state["problem"]
        method  = state["method"]
        p_refs  = problem.get("references", [])
        m_refs  = method.get("references", [])
        all_refs = {r.get("citation", ""): r for r in p_refs + m_refs}
        ref_context = "\n".join(
            f"- {cit}: {r.get('relevance','')}" for cit, r in list(all_refs.items())[:8]
        ) or "None provided."
        baselines = method.get("baselines", [])

        return self.call_json([{"role": "user", "content": f"""
You are writing the experiments section of a top-tier research paper.

RESEARCH PROBLEM:
{problem['text']}

PROPOSED METHODOLOGY:
{method['text']}

BASELINES TO COMPARE AGAINST:
{chr(10).join('- ' + b for b in baselines) if baselines else '(see method section)'}

RELEVANT PRIOR WORK:
{ref_context}

Your task: design a complete, rigorous, reproducible experiment plan that definitively validates
the proposed method and would satisfy reviewers at NeurIPS, ICML, or ACL.

REQUIRED SECTIONS (include ALL of them):

1. RESEARCH HYPOTHESIS (2-3 sentences)
   - A precise, falsifiable claim this experiment tests.
   - State what "success" looks like quantitatively (e.g., "outperforms all baselines by ≥3 BLEU points").
   - State what "failure" would look like and what it would mean.

2. DATASETS (4-6 datasets)
   - Specific, named datasets with: size (# samples), domain, split rationale.
   - Include at least one in-distribution and one out-of-distribution dataset.
   - Include dataset paper citations. Explain why each dataset is appropriate.

3. EVALUATION METRICS (4-6 metrics)
   - Specific metrics with justification (e.g., "ROUGE-L for fluency", "BERTScore for semantic similarity").
   - Include both automatic and human evaluation where applicable.
   - Specify statistical significance testing procedure (e.g., "bootstrap resampling, p < 0.05").

4. EXPERIMENTAL SETUP (detailed)
   - Hardware: specific GPU type and count, memory requirements.
   - Model: exact architecture and size (e.g., "LLaMA-3-8B fine-tuned with LoRA r=16").
   - Training: optimizer, learning rate schedule, batch size, number of epochs.
   - Reproducibility: random seeds policy, number of runs, variance reporting.

5. COMPARISON PROTOCOL (5-7 numbered steps)
   - Exactly how you compare your method vs. each baseline.
   - Include hyperparameter tuning procedure for baselines (to ensure fair comparison).
   - How you handle missing baselines from prior work.

6. EXPECTED RESULTS (quantitative)
   - What specific numbers do you expect on each dataset/metric?
   - What margin constitutes a meaningful improvement (e.g., "≥2 BLEU is practically significant")?
   - What would be surprising and what would be expected?

7. ABLATION STUDIES (4-5 specific ablations)
   - Which components to ablate and exactly what each ablation proves.
   - Include component removal, architecture variants, and data ablations.

8. FAILURE ANALYSIS
   - What negative results would be informative?
   - Which error categories will you analyze and how?

Return JSON with EXACTLY these keys:
{{
  "experiment_text": "<detailed multi-paragraph experiment design covering ALL 8 sections above — at least 6 paragraphs>",
  "experiment_rationale": "<why these specific datasets, metrics, and protocol are the right choices for validating this method>",
  "datasets": [
    "Dataset 1: <name> — <size>, <domain>, <why appropriate>",
    "Dataset 2: ...",
    ...4-6 datasets...
  ],
  "metrics": [
    "Metric 1: <name> — <justification for this specific problem>",
    "Metric 2: ...",
    ...4-6 metrics...
  ],
  "ablations": [
    "Ablation 1: Remove <component X> to show <Y contributes Z improvement>",
    "Ablation 2: ...",
    ...4-5 ablations...
  ],
  "references": [
    {{"citation": "Author et al. (Year, Venue) - Title", "relevance": "<used as dataset/baseline/evaluation protocol>"}},
    ...5-7 references...
  ]
}}

CRITICAL: Be specific. Name actual datasets (SQuAD, MS-MARCO, etc.), metrics (ROUGE-L, F1, perplexity),
and hardware (A100-80GB). The experiment must be reproducible by another lab.
"""}])

    def refine(self, state: dict, feedbacks: dict) -> dict:
        fb_lines = "\n".join(
            f"  [{dim.upper()}] score={info.get('score','?')}/10 — {info.get('feedback','')}"
            for dim, info in feedbacks.items()
        )
        existing_refs = state["experiment"].get("references", [])
        ref_context = "\n".join(
            f"- {r.get('citation','')}: {r.get('relevance','')}"
            for r in existing_refs
        ) if existing_refs else "None yet."

        return self.call_json([{"role": "user", "content": f"""
You are revising a research experiment design based on expert reviewer feedback.

RESEARCH PROBLEM:
{state['problem']['text']}

PROPOSED METHOD:
{state['method']['text']}

CURRENT EXPERIMENT DESIGN:
{state['experiment']['text']}

CURRENT RATIONALE:
{state['experiment']['rationale']}

CURRENT DATASETS: {state['experiment'].get('datasets', [])}
CURRENT METRICS: {state['experiment'].get('metrics', [])}
CURRENT ABLATIONS: {state['experiment'].get('ablations', [])}

KNOWN REFERENCES:
{ref_context}

REVIEWER FEEDBACK — address each issue explicitly:
{fb_lines}

REVISION INSTRUCTIONS:
- NOVELTY low (< 7/10): Add ablations or analyses that no prior work has performed.
  Compare on newer benchmarks not used in baseline papers. Add a novel evaluation dimension.
- FEASIBILITY low (< 7/10): Reduce scope to what 2-3 A100 GPUs can handle in ≤1 week.
  Specify exact compute budget. Use parameter-efficient methods (LoRA, quantization) if needed.
- CLARITY low (< 7/10): Add a precise hyperparameter table. Write step-by-step protocol so
  another lab can reproduce results. Add a reproducibility checklist.
- GROUNDING low (< 7/10): Cite the benchmark papers, dataset papers, and prior evaluation protocols
  by name. Every design choice should have a justification from prior work.
- IMPACT low (< 7/10): Add a real-world application case study or downstream task evaluation.
  Quantify the practical significance of the expected improvement.

Return JSON with EXACTLY these keys:
{{
  "experiment_text": "<improved, detailed experiment design — at least 6 paragraphs>",
  "experiment_rationale": "<what changed and why the updated design is more convincing to reviewers>",
  "datasets": ["Updated dataset 1 — description", ...],
  "metrics": ["Updated metric 1 — justification", ...],
  "ablations": ["Updated ablation 1: remove X to show Y", ...],
  "references": [
    {{"citation": "Author et al. (Year, Venue) - Title", "relevance": "<specific usage in experiment>"}},
    ...
  ]
}}
"""}])
