"use client";

type Memory = {
  last_query: string | null;
  problematic_aspects: string[];
  action_count: Record<string, number>;
};

export function TrajectoryMemoryPanel({ memory }: { memory: Memory | undefined }) {
  if (!memory) return null;
  return (
    <div className="card">
      <h3>Trajectory Memory</h3>
      <div style={{ display: "grid", gap: 8 }}>
        <div>
          <div className="muted">last_query</div>
          <div>{memory.last_query || <span className="muted">(none)</span>}</div>
        </div>
        <div>
          <div className="muted">problematic_aspects</div>
          <div className="pill-row">
            {memory.problematic_aspects.length === 0 ? (
              <span className="muted">(none)</span>
            ) : (
              memory.problematic_aspects.map((a) => (
                <span key={a} className="tag e">
                  {a}
                </span>
              ))
            )}
          </div>
        </div>
        <div>
          <div className="muted">action_count</div>
          <div className="pill-row">
            {Object.keys(memory.action_count).length === 0 ? (
              <span className="muted">(none)</span>
            ) : (
              Object.entries(memory.action_count).map(([k, v]) => (
                <span key={k} className="tag score">
                  {k} ×<span className="score-cell">{v}</span>
                </span>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
