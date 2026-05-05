"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { createQuest, listQuests, type QuestSummary } from "@/lib/api";

const EXAMPLES = [
  "Low-resource code generation for scientific Python notebooks",
  "Protein folding uncertainty quantification with conformal prediction",
  "Causal discovery in high-dimensional single-cell RNA-seq data",
  "Fluid dynamics simulation acceleration with physics-informed neural nets",
];

export default function Home() {
  const router = useRouter();
  const [topic, setTopic] = useState(EXAMPLES[0]);
  const [rollouts, setRollouts] = useState(4);
  const [depth, setDepth] = useState(3);
  const [submitting, setSubmitting] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [recent, setRecent] = useState<QuestSummary[]>([]);

  useEffect(() => {
    listQuests()
      .then((r) => setRecent(r.quests.slice(-6).reverse()))
      .catch(() => {});
  }, []);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    setErr(null);
    try {
      const res = await createQuest({
        topic: topic.trim(),
        n_rollouts: rollouts,
        max_depth: depth,
      });
      router.push(`/quests/${res.quest_id}`);
    } catch (e: any) {
      setErr(e.message || String(e));
      setSubmitting(false);
    }
  }

  return (
    <main className="layout" style={{ gridTemplateColumns: "minmax(0, 1fr)" }}>
      <div className="col" style={{ maxWidth: 720, margin: "0 auto", width: "100%" }}>
        <div className="card">
          <h3>New quest</h3>
          <form onSubmit={onSubmit} style={{ display: "flex", flexDirection: "column", gap: 12 }}>
            <label>
              <div className="muted" style={{ marginBottom: 4 }}>Seed topic</div>
              <textarea
                rows={3}
                value={topic}
                onChange={(e) => setTopic(e.target.value)}
                placeholder="Describe the research question you want to explore..."
                required
                minLength={4}
              />
            </label>

            <div style={{ display: "flex", gap: 12 }}>
              <label style={{ flex: 1 }}>
                <div className="muted" style={{ marginBottom: 4 }}>
                  Rollouts: <span className="score-cell">{rollouts}</span>
                </div>
                <input
                  type="range"
                  min={1}
                  max={12}
                  value={rollouts}
                  onChange={(e) => setRollouts(Number(e.target.value))}
                />
              </label>
              <label style={{ flex: 1 }}>
                <div className="muted" style={{ marginBottom: 4 }}>
                  Max depth: <span className="score-cell">{depth}</span>
                </div>
                <input
                  type="range"
                  min={1}
                  max={5}
                  value={depth}
                  onChange={(e) => setDepth(Number(e.target.value))}
                />
              </label>
            </div>

            <div className="pill-row">
              {EXAMPLES.map((ex) => (
                <button
                  type="button"
                  key={ex}
                  className="tag"
                  onClick={() => setTopic(ex)}
                  style={{ border: "none", cursor: "pointer" }}
                >
                  {ex.slice(0, 50)}…
                </button>
              ))}
            </div>

            {err && <div style={{ color: "#ff8787" }}>{err}</div>}
            <button className="primary" type="submit" disabled={submitting}>
              {submitting ? "Starting…" : "Launch Quest"}
            </button>
          </form>
        </div>

        {recent.length > 0 && (
          <div className="card">
            <h3>Recent quests</h3>
            <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
              {recent.map((q) => (
                <a
                  key={q.quest_id}
                  href={`/quests/${q.quest_id}`}
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    gap: 12,
                    padding: "8px 10px",
                    border: "1px solid #1f2a3a",
                    borderRadius: 6,
                  }}
                >
                  <span style={{ overflow: "hidden", textOverflow: "ellipsis" }}>{q.topic}</span>
                  <span className={`tag ${q.status === "done" ? "p" : q.status === "error" ? "e" : "m"}`}>
                    {q.status}
                  </span>
                </a>
              ))}
            </div>
          </div>
        )}

        <div className="card">
          <h3>How it works</h3>
          <div className="muted" style={{ lineHeight: 1.7 }}>
            Every node in the search tree is a <em>Tripartite Object</em> with
            [P]roblem / [M]ethod / [E]xperiment components. 15 parallel
            validators (5 dimensions × 3 components) score each node. Trajectory
            memory prevents duplicate retrievals and bounds dead-end branches.
            UCT on the weighted 15-D mean drives selection; the best leaf
            becomes your Discovery Pack.
          </div>
        </div>
      </div>
    </main>
  );
}
