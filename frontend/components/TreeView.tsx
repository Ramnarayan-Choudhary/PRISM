"use client";

import type { TreeNodeDTO } from "@/lib/api";

type Props = {
  root: TreeNodeDTO | null;
  selected: string | null;
  onSelect: (id: string) => void;
};

type LaidOut = {
  id: string;
  x: number;
  y: number;
  parent: string | null;
  mean: number;
  action: string | null;
  depth: number;
  visits: number;
};

const NODE_W = 150;
const NODE_H = 50;
const H_GAP = 28;
const V_GAP = 90;

function layout(node: TreeNodeDTO, depth: number, cursor: { x: number }, out: LaidOut[], parent: string | null) {
  const mean = computeMean(node);
  if (!node.children || node.children.length === 0) {
    out.push({
      id: node.prsm_id,
      x: cursor.x,
      y: depth * V_GAP + 20,
      parent,
      mean,
      action: node.action,
      depth,
      visits: node.visits,
    });
    cursor.x += NODE_W + H_GAP;
    return;
  }

  const startX = cursor.x;
  for (const c of node.children) layout(c, depth + 1, cursor, out, node.prsm_id);
  const endX = cursor.x - H_GAP - NODE_W;
  const centerX = (startX + endX) / 2;

  out.push({
    id: node.prsm_id,
    x: centerX,
    y: depth * V_GAP + 20,
    parent,
    mean,
    action: node.action,
    depth,
    visits: node.visits,
  });
}

function computeMean(n: TreeNodeDTO): number {
  const scores = [
    ...Object.values(n.state.problem?.scores || {}),
    ...Object.values(n.state.method?.scores || {}),
    ...Object.values(n.state.experiment?.scores || {}),
  ];
  if (!scores.length) return 0;
  return scores.reduce((a, b) => a + b, 0) / scores.length;
}

function colorForMean(m: number): string {
  if (m < 5) return "#ff8787";
  if (m < 7) return "#ffd77a";
  return "#7de7b6";
}

export function TreeView({ root, selected, onSelect }: Props) {
  if (!root) return <div className="muted">(no tree yet)</div>;
  const nodes: LaidOut[] = [];
  layout(root, 0, { x: 0 }, nodes, null);

  const width = Math.max(...nodes.map((n) => n.x)) + NODE_W + 20;
  const height = Math.max(...nodes.map((n) => n.y)) + NODE_H + 40;

  const byId: Record<string, LaidOut> = Object.fromEntries(nodes.map((n) => [n.id, n]));

  return (
    <div style={{ overflow: "auto", maxHeight: 520 }}>
      <svg width={width} height={height}>
        {nodes.map((n) =>
          n.parent ? (
            <line
              key={`e-${n.id}`}
              x1={byId[n.parent].x + NODE_W / 2}
              y1={byId[n.parent].y + NODE_H}
              x2={n.x + NODE_W / 2}
              y2={n.y}
              stroke="#1f2a3a"
            />
          ) : null
        )}
        {nodes.map((n) => {
          const isSel = n.id === selected;
          return (
            <g
              key={n.id}
              transform={`translate(${n.x},${n.y})`}
              style={{ cursor: "pointer" }}
              onClick={() => onSelect(n.id)}
            >
              <rect
                width={NODE_W}
                height={NODE_H}
                rx={8}
                fill={isSel ? "#162238" : "#121826"}
                stroke={isSel ? "#6ed7ff" : "#1f2a3a"}
                strokeWidth={isSel ? 2 : 1}
              />
              <circle cx={12} cy={12} r={5} fill={colorForMean(n.mean)} />
              <text x={24} y={16} fontSize={11} fill="#e6ecf3">
                d{n.depth} · v{n.visits}
              </text>
              <text x={8} y={32} fontSize={10} fill="#9fb3c8">
                {n.action || "init"}
              </text>
              <text x={8} y={46} fontSize={10} fill={colorForMean(n.mean)}>
                15D mean {n.mean.toFixed(1)}
              </text>
            </g>
          );
        })}
      </svg>
    </div>
  );
}
