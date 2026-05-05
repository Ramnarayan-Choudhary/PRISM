"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  getDiscoveryPack,
  getQuest,
  openEventStream,
  type QuestSummary,
  type TreeNodeDTO,
} from "@/lib/api";
import { Radar15D } from "@/components/Radar15D";
import { TripartiteCard } from "@/components/TripartiteCard";
import { TreeView } from "@/components/TreeView";
import { EventStream, type PrismEvent } from "@/components/EventStream";
import { TrajectoryMemoryPanel } from "@/components/TrajectoryMemoryPanel";

function findNode(root: TreeNodeDTO | null | undefined, id: string | null): TreeNodeDTO | null {
  if (!root || !id) return null;
  if (root.prsm_id === id) return root;
  for (const c of root.children || []) {
    const hit = findNode(c, id);
    if (hit) return hit;
  }
  return null;
}

function bestLeaf(root: TreeNodeDTO | null | undefined): TreeNodeDTO | null {
  if (!root) return null;
  let best: TreeNodeDTO = root;
  let bestScore = meanOf(root);
  const walk = (n: TreeNodeDTO) => {
    const s = meanOf(n);
    if (s > bestScore) {
      best = n;
      bestScore = s;
    }
    (n.children || []).forEach(walk);
  };
  walk(root);
  return best;
}

function meanOf(n: TreeNodeDTO): number {
  const scores = [
    ...Object.values(n.state.problem?.scores || {}),
    ...Object.values(n.state.method?.scores || {}),
    ...Object.values(n.state.experiment?.scores || {}),
  ];
  if (!scores.length) return 0;
  return scores.reduce((a, b) => a + b, 0) / scores.length;
}

export default function QuestPage({ params }: { params: { id: string } }) {
  const id = params.id;
  const [quest, setQuest] = useState<QuestSummary | null>(null);
  const [events, setEvents] = useState<PrismEvent[]>([]);
  const [selected, setSelected] = useState<string | null>(null);
  const [pack, setPack] = useState<string | null>(null);
  const esRef = useRef<EventSource | null>(null);

  const refresh = useCallback(async () => {
    try {
      const q = await getQuest(id);
      setQuest(q);
      if (q.status === "done" && !pack) {
        try {
          const p = await getDiscoveryPack(id);
          setPack(p);
        } catch {}
      }
    } catch {}
  }, [id, pack]);

  useEffect(() => {
    refresh();
    const es = openEventStream(id);
    esRef.current = es;
    const handler = (e: MessageEvent) => {
      try {
        const payload = JSON.parse(e.data) as PrismEvent;
        setEvents((prev) => [...prev, payload].slice(-250));
        refresh();
      } catch {}
    };
    es.addEventListener("message", handler);
    const kinds = [
      "quest.start",
      "init.start",
      "init.complete",
      "rollout.start",
      "rollout.complete",
      "rollout.terminal",
      "rollout.error",
      "select",
      "expand.action",
      "evaluate.start",
      "evaluate.complete",
      "backprop",
      "quest.complete",
      "quest.final",
    ];
    kinds.forEach((k) => es.addEventListener(k, handler as EventListener));
    es.onerror = () => {
      es.close();
    };
    return () => {
      esRef.current?.close();
    };
  }, [id, refresh]);

  const root = quest?.root || null;
  const selectedNode = useMemo(() => {
    if (!root) return null;
    return findNode(root, selected) || bestLeaf(root);
  }, [root, selected]);

  const scores = useMemo(() => {
    if (!selectedNode) {
      return {
        problem: {},
        method: {},
        experiment: {},
      };
    }
    return {
      problem: selectedNode.state.problem?.scores || {},
      method: selectedNode.state.method?.scores || {},
      experiment: selectedNode.state.experiment?.scores || {},
    };
  }, [selectedNode]);

  return (
    <main className="layout">
      <section className="col">
        <div className="card">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline" }}>
            <h3>MCTS Tree</h3>
            <span className="muted">
              status: <span className="tag">{quest?.status || "…"}</span>
            </span>
          </div>
          <div style={{ marginBottom: 8 }} className="muted">
            topic: {quest?.topic || "…"}
          </div>
          <TreeView root={root} selected={selected} onSelect={setSelected} />
        </div>

        {selectedNode && (
          <>
            <TripartiteCard label="P" color="p" state={selectedNode.state.problem} />
            <TripartiteCard label="M" color="m" state={selectedNode.state.method} />
            <TripartiteCard label="E" color="e" state={selectedNode.state.experiment} />
          </>
        )}
      </section>

      <aside className="col">
        <div className="card" style={{ display: "flex", justifyContent: "center" }}>
          <Radar15D scores={scores} />
        </div>

        <TrajectoryMemoryPanel memory={selectedNode?.state.memory} />

        <div className="card">
          <h3>Live events (SSE)</h3>
          <EventStream events={events} />
        </div>

        {pack && (
          <div className="card">
            <h3>Discovery Pack</h3>
            <pre
              style={{
                maxHeight: 380,
                overflow: "auto",
                whiteSpace: "pre-wrap",
                fontSize: 12,
                lineHeight: 1.5,
              }}
            >
              {pack}
            </pre>
          </div>
        )}
      </aside>
    </main>
  );
}
