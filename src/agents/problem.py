"""[P] Problem Agent — generate and refine publication-quality problem statements."""
from __future__ import annotations

from .base import BaseAgent


class ProblemAgent(BaseAgent):
    temperature = 0.7
    _required_keys = ["problem_text", "problem_rationale", "key_challenges", "references"]
    system_prompt = """\
You are a senior research scientist with deep expertise across AI, ML, computational biology,
physics, and related fields. You write problem statements at the level of a Nature, NeurIPS, or
ACL paper introduction — precise, well-grounded in prior art, and with a clearly articulated gap
that motivates the work. You always respond in valid JSON."""

    def generate(self, topic: str) -> dict:
        return self.call_json([{"role": "user", "content": f"""
You are writing the opening section of a top-tier research paper.

Research Topic: {topic}

Your task: write a comprehensive, publication-quality problem statement with the following structure.
Each section must be specific, grounded, and substantive — not generic or vague.

REQUIRED SECTIONS (include ALL of them):

1. BACKGROUND (4-6 sentences)
   - Describe the current state of the art with named methods, systems, or benchmarks.
   - Reference 2-3 specific recent works by name (e.g., "GPT-4 (OpenAI, 2023)", "LLaMA 2 (Touvron et al., 2023)").
   - Explain what these methods can and cannot do.

2. THE GAP (3-4 sentences)
   - Identify the specific, concrete limitation or unexplored angle that current work misses.
   - Quantify the gap where possible (e.g., "accuracy drops from 92% to 71% on out-of-domain data").
   - Explain why this gap matters and why it has not been addressed.

3. PROBLEM STATEMENT (2-3 sentences)
   - A precise, falsifiable statement of the research problem.
   - Should directly follow from the gap identified above.
   - Must be specific enough that a researcher knows exactly what to solve.

4. SCIENTIFIC SIGNIFICANCE (2-3 sentences)
   - Concrete downstream applications and who benefits.
   - Quantitative estimate of impact where possible.
   - Why now — what makes this the right time to solve this.

5. KEY CHALLENGES (exactly 4-5 bullet points)
   - Technical or empirical obstacles that make this problem hard.
   - Each challenge should be specific and non-trivial.
   - Not just general ML challenges — specific to this problem.

6. REFERENCES (5-7 entries)
   - Real or highly plausible papers directly relevant to this problem.
   - Include authors, year, venue, and specific relevance to this problem.

Return a JSON object with EXACTLY these keys:
{{
  "problem_text": "<detailed multi-paragraph text covering sections 1-4 above, written as flowing prose>",
  "problem_rationale": "<why this specific framing is the right one — what makes it novel, tractable, and impactful>",
  "key_challenges": [
    "Challenge 1: <specific technical/empirical obstacle>",
    "Challenge 2: ...",
    "Challenge 3: ...",
    "Challenge 4: ...",
    "Challenge 5: ..."
  ],
  "references": [
    {{"citation": "Author et al. (Year, Venue) - Title", "relevance": "<specific relevance to this problem>"}},
    ...5-7 references...
  ]
}}

CRITICAL: The problem_text must be at least 4 paragraphs. Be specific — name actual models,
datasets, metrics, and numbers. Write at the quality level required for NeurIPS or ACL submission.
"""}])

    def refine(self, state: dict, feedbacks: dict) -> dict:
        fb_lines = "\n".join(
            f"  [{dim.upper()}] score={info.get('score','?')}/10 — {info.get('feedback','')}"
            for dim, info in feedbacks.items()
        )
        existing_refs = state["problem"].get("references", [])
        ref_context = "\n".join(
            f"- {r.get('citation','')}: {r.get('relevance','')}"
            for r in existing_refs
        ) if existing_refs else "None yet."
        existing_challenges = state["problem"].get("key_challenges", [])

        return self.call_json([{"role": "user", "content": f"""
You are revising a research problem statement based on expert reviewer feedback.

CURRENT PROBLEM STATEMENT:
{state['problem']['text']}

CURRENT RATIONALE:
{state['problem']['rationale']}

CURRENT KEY CHALLENGES:
{chr(10).join('- ' + c for c in existing_challenges) if existing_challenges else '(none)'}

KNOWN REFERENCES:
{ref_context}

REVIEWER FEEDBACK — address each issue explicitly:
{fb_lines}

REVISION INSTRUCTIONS:
- NOVELTY low (< 7/10): Sharpen what makes this problem genuinely new. Contrast with 2-3 specific prior works
  by name. Add a sentence explicitly stating: "Unlike [X] which does Y, our formulation Z..."
- GROUNDING low (< 7/10): Anchor every claim in named literature. Add actual paper citations. Remove any
  unsupported assertion. Include benchmark names and numbers.
- CLARITY low (< 7/10): Tighten the problem statement. Remove vague terms like "effectively" or "improve".
  Replace with precise statements: "reduce X by at least Y% on benchmark Z".
- FEASIBILITY low (< 7/10): Explain why the problem is tractable within 1-2 years given current compute
  and data availability. Reference existing tools or datasets that make it possible.
- IMPACT low (< 7/10): Quantify the downstream value. Who benefits, how many, by what measurable metric.
  Include a real-world application case.

Produce a significantly improved version. Return JSON with EXACTLY these keys:
{{
  "problem_text": "<improved, detailed multi-paragraph problem statement — at least 4 paragraphs>",
  "problem_rationale": "<what changed, why the update addresses the reviewer concerns, and why this framing is stronger>",
  "key_challenges": ["Updated challenge 1", "Updated challenge 2", "Updated challenge 3", "Updated challenge 4", "Updated challenge 5"],
  "references": [
    {{"citation": "Author et al. (Year, Venue) - Title", "relevance": "<specific relevance>"}},
    ...5-7 references...
  ]
}}
"""}])
