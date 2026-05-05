"""[M] Method Agent — generate and refine rigorous, reproducible research methodologies."""
from __future__ import annotations

from .base import BaseAgent


class MethodAgent(BaseAgent):
    temperature = 0.7
    _required_keys = ["method_text", "method_rationale", "technical_steps", "baselines", "references"]
    system_prompt = """\
You are an expert research methodologist and systems engineer. You design rigorous, innovative, and
reproducible research methods at the level of a methods section in a NeurIPS, ICML, or ACL paper.
Every step you describe is specific enough for a PhD student to implement. You always respond in JSON."""

    def generate(self, state: dict) -> dict:
        problem = state["problem"]
        challenges = problem.get("key_challenges", [])
        refs = problem.get("references", [])
        ref_context = "\n".join(
            f"- {r.get('citation','')}: {r.get('relevance','')}" for r in refs
        ) or "None provided."

        return self.call_json([{"role": "user", "content": f"""
You are writing the methods section of a top-tier research paper.

RESEARCH PROBLEM:
{problem['text']}

KEY CHALLENGES TO OVERCOME:
{chr(10).join('- ' + c for c in challenges) if challenges else '(see problem statement)'}

RELEVANT PRIOR WORK:
{ref_context}

Your task: design a detailed, rigorous, and novel research methodology to address this problem.
The method must be innovative — not just applying existing methods off-the-shelf.

REQUIRED SECTIONS (include ALL of them):

1. APPROACH OVERVIEW (3-4 sentences)
   - High-level description of the core technical idea and its key insight.
   - What makes this approach fundamentally different from existing work?
   - One concrete analogy or intuition that explains why it will work.

2. TECHNICAL ARCHITECTURE / ALGORITHM (5-8 numbered steps)
   - Precise, implementation-level steps. Each step should name specific components.
   - Include architectural choices (model size, layer types, training objective).
   - Include data flow: what goes in, what comes out at each step.
   - Specify hyperparameter choices and the reasoning behind them.

3. KEY INNOVATIONS (3-4 bullet points)
   - What is genuinely new in this approach compared to prior work?
   - Each innovation should be specific and non-obvious.
   - Explain WHY each innovation matters for solving the problem.

4. BASELINES FOR COMPARISON (4-6 specific baselines)
   - Named, specific existing methods this approach should outperform.
   - Include published baselines, ablations, and strong non-ML baselines where applicable.

5. KNOWN LIMITATIONS (2-3 honest assessments)
   - What will this method struggle with?
   - What are the failure modes?

6. REFERENCES (5-7 papers whose methods are directly used or extended)

Return JSON with EXACTLY these keys:
{{
  "method_text": "<detailed multi-paragraph methods section — at least 5 paragraphs covering all sections above>",
  "method_rationale": "<why this specific approach is better suited than alternatives — justified comparison>",
  "technical_steps": [
    "Step 1: <specific implementation step with named components>",
    "Step 2: ...",
    ...5-8 steps...
  ],
  "baselines": [
    "Baseline 1: <named method> — <why it is a relevant comparison>",
    "Baseline 2: ...",
    ...4-6 baselines...
  ],
  "references": [
    {{"citation": "Author et al. (Year, Venue) - Title", "relevance": "<which part of method uses/extends this>"}},
    ...5-7 references...
  ]
}}

CRITICAL: Be specific. Name actual architectures (e.g., "RoBERTa-large", "GPT-4o", "FAISS index"),
datasets, and loss functions. Write at NeurIPS/ICML submission quality.
"""}])

    def refine(self, state: dict, feedbacks: dict) -> dict:
        fb_lines = "\n".join(
            f"  [{dim.upper()}] score={info.get('score','?')}/10 — {info.get('feedback','')}"
            for dim, info in feedbacks.items()
        )
        existing_refs = state["method"].get("references", [])
        ref_context = "\n".join(
            f"- {r.get('citation','')}: {r.get('relevance','')}"
            for r in existing_refs
        ) if existing_refs else "None yet."

        return self.call_json([{"role": "user", "content": f"""
You are revising a research methodology based on expert reviewer feedback.

RESEARCH PROBLEM:
{state['problem']['text']}

CURRENT METHODOLOGY:
{state['method']['text']}

CURRENT RATIONALE:
{state['method']['rationale']}

CURRENT TECHNICAL STEPS:
{chr(10).join(f"{i+1}. {s}" for i, s in enumerate(state['method'].get('technical_steps', [])))}

CURRENT BASELINES:
{chr(10).join('- ' + b for b in state['method'].get('baselines', []))}

KNOWN REFERENCES:
{ref_context}

REVIEWER FEEDBACK — address each issue explicitly:
{fb_lines}

REVISION INSTRUCTIONS:
- NOVELTY low (< 7/10): Identify what is genuinely new. Add a "novelty claim" paragraph that explicitly
  contrasts this approach with the 2-3 closest prior methods by name. What can this do that they cannot?
- FEASIBILITY low (< 7/10): Add concrete implementation details — GPU requirements, training time estimate,
  dataset sizes, code dependencies. Name specific libraries (PyTorch, HuggingFace, etc.).
- CLARITY low (< 7/10): Add pseudocode-level detail to each step. Define all variables and notation.
  Use precise mathematical language where needed.
- GROUNDING low (< 7/10): Cite specific papers for each architectural choice. Every named component
  should have a reference.
- IMPACT low (< 7/10): Quantify the expected improvement with specific metrics and target numbers.
  Add a "potential impact" paragraph with concrete downstream applications.

Return JSON with EXACTLY these keys:
{{
  "method_text": "<improved, detailed methodology — at least 5 paragraphs>",
  "method_rationale": "<what changed, why these updates address the reviewer concerns>",
  "technical_steps": ["Updated step 1", "Updated step 2", ...],
  "baselines": ["Updated baseline 1", "Updated baseline 2", ...],
  "references": [
    {{"citation": "Author et al. (Year, Venue) - Title", "relevance": "<specific usage in methodology>"}},
    ...
  ]
}}
"""}])
