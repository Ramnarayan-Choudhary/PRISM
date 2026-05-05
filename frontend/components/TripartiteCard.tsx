"use client";

import type { ComponentStateDTO } from "@/lib/api";

function scoreClass(n: number): string {
  if (!n) return "";
  if (n < 6) return "score-low";
  if (n < 8) return "score-mid";
  return "score-hi";
}

function ScoreRow({ scores }: { scores: Record<string, number> }) {
  const dims = ["novelty", "feasibility", "clarity", "grounding", "impact"];
  return (
    <div className="pill-row" style={{ marginTop: 8 }}>
      {dims.map((d) => (
        <span key={d} className="tag score">
          {d.slice(0, 3)} <span className={`score-cell ${scoreClass(scores[d] ?? 0)}`}>{scores[d] ?? 0}</span>
        </span>
      ))}
    </div>
  );
}

export function TripartiteCard({
  label,
  color,
  state,
}: {
  label: "P" | "M" | "E";
  color: "p" | "m" | "e";
  state: ComponentStateDTO | undefined;
}) {
  const empty = !state || !state.text;
  return (
    <div className="card" style={{ display: "flex", flexDirection: "column", gap: 6 }}>
      <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between" }}>
        <span className={`tag ${color}`}>
          [{label}]{" "}
          {label === "P" ? "Problem" : label === "M" ? "Method" : "Experiment"}
        </span>
        {state && (
          <span className="muted score-cell">
            mean{" "}
            {(
              Object.values(state.scores || {}).reduce((a, b) => a + b, 0) /
              Math.max(Object.keys(state.scores || {}).length, 1)
            ).toFixed(1)}
          </span>
        )}
      </div>
      <div style={{ whiteSpace: "pre-wrap", lineHeight: 1.55 }}>
        {empty ? <span className="muted">(not yet generated)</span> : state?.text}
      </div>
      {state?.rationale && (
        <details>
          <summary className="muted" style={{ cursor: "pointer" }}>rationale</summary>
          <div style={{ whiteSpace: "pre-wrap", marginTop: 4 }}>{state.rationale}</div>
        </details>
      )}
      {state && <ScoreRow scores={state.scores || {}} />}
    </div>
  );
}
