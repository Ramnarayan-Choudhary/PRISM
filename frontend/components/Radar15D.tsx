"use client";

type Component = "problem" | "method" | "experiment";
const DIMS = ["novelty", "feasibility", "clarity", "grounding", "impact"] as const;
const COMPS: Component[] = ["problem", "method", "experiment"];
const COLORS: Record<Component, string> = {
  problem: "#7de7b6",
  method: "#ffc27d",
  experiment: "#c47dff",
};

export type Radar15DProps = {
  scores: {
    problem: Record<string, number>;
    method: Record<string, number>;
    experiment: Record<string, number>;
  };
  size?: number;
};

export function Radar15D({ scores, size = 320 }: Radar15DProps) {
  const cx = size / 2;
  const cy = size / 2;
  const R = size / 2 - 24;
  const total = 15;
  const points = COMPS.flatMap((c) =>
    DIMS.map((d) => ({ component: c, dim: d, score: scores[c]?.[d] ?? 0 }))
  );
  const angle = (i: number) => (2 * Math.PI * i) / total - Math.PI / 2;
  const rings = [2, 4, 6, 8, 10];

  return (
    <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`}>
      {rings.map((r) => (
        <circle
          key={r}
          cx={cx}
          cy={cy}
          r={(R * r) / 10}
          fill="none"
          stroke="#1f2a3a"
          strokeDasharray="2 2"
        />
      ))}
      {points.map((_, i) => {
        const a = angle(i);
        return (
          <line
            key={i}
            x1={cx}
            y1={cy}
            x2={cx + R * Math.cos(a)}
            y2={cy + R * Math.sin(a)}
            stroke="#1f2a3a"
          />
        );
      })}
      {COMPS.map((c, ci) => {
        const polyPoints = DIMS.map((d, di) => {
          const i = ci * DIMS.length + di;
          const a = angle(i);
          const score = scores[c]?.[d] ?? 0;
          const r = (R * Math.max(score, 0)) / 10;
          return `${cx + r * Math.cos(a)},${cy + r * Math.sin(a)}`;
        });
        const first = polyPoints[0];
        // Close polygon back to first vertex of this component (triangle)
        return (
          <polygon
            key={c}
            points={`${polyPoints.join(" ")} ${first}`}
            fill={COLORS[c]}
            fillOpacity={0.18}
            stroke={COLORS[c]}
            strokeWidth={1.4}
          />
        );
      })}
      {points.map((p, i) => {
        const a = angle(i);
        const lr = R + 12;
        const lx = cx + lr * Math.cos(a);
        const ly = cy + lr * Math.sin(a);
        return (
          <text
            key={i}
            x={lx}
            y={ly}
            fontSize={9}
            fill={COLORS[p.component]}
            textAnchor="middle"
            dominantBaseline="middle"
          >
            {p.dim.slice(0, 3)}
          </text>
        );
      })}
      <text
        x={cx}
        y={cy}
        textAnchor="middle"
        dominantBaseline="middle"
        fontSize={10}
        fill="#9fb3c8"
      >
        15D
      </text>
    </svg>
  );
}
