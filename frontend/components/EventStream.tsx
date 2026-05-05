"use client";

import { useEffect, useRef } from "react";

export type PrismEvent = {
  ts: number;
  kind: string;
  step?: number | null;
  [k: string]: unknown;
};

type Props = {
  events: PrismEvent[];
};

function fmtTime(ts: number): string {
  const d = new Date(ts * 1000);
  return d.toTimeString().slice(0, 8);
}

export function EventStream({ events }: Props) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    if (ref.current) ref.current.scrollTop = ref.current.scrollHeight;
  }, [events]);

  return (
    <div
      ref={ref}
      style={{
        maxHeight: 300,
        overflowY: "auto",
        borderRadius: 6,
        background: "#0b111c",
        padding: 6,
      }}
    >
      {events.length === 0 && <div className="muted" style={{ padding: 8 }}>Waiting for events…</div>}
      {events.map((e, i) => (
        <div key={i} className={`event step${e.step ?? 0}`}>
          <span className="muted">{fmtTime(e.ts)}</span>{" "}
          <span style={{ color: "#6ed7ff" }}>{e.kind}</span>
          {e.step ? <span className="muted"> · step{e.step}</span> : null}
          {typeof e.reward === "number" ? <> · reward {(e.reward as number).toFixed(2)}</> : null}
          {typeof e.mean_15d === "number" ? <> · 15D {(e.mean_15d as number).toFixed(2)}</> : null}
          {e.action ? <> · {String(e.action)}</> : null}
        </div>
      ))}
    </div>
  );
}
