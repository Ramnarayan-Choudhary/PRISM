import { useQuestStore, findNode } from '../store/questStore'

const DIMS = ['novelty', 'feasibility', 'clarity', 'grounding', 'impact'] as const
const LABELS = ['nov', 'fea', 'cla', 'gro', 'imp']
const N = DIMS.length
const CX = 110, CY = 100, R = 72

function angle(i: number) { return (Math.PI * 2 * i / N) - Math.PI / 2 }
function pt(r: number, i: number): [number, number] {
  return [CX + r * Math.cos(angle(i)), CY + r * Math.sin(angle(i))]
}
function polygon(scores: number[]): string {
  return scores.map((s, i) => {
    const [x, y] = pt(R * Math.min(s, 10) / 10, i)
    return `${x},${y}`
  }).join(' ')
}

const COMP_STYLES = [
  { key: 'problem',    fill: 'rgba(99,153,34,0.18)',    stroke: '#639922', dot: '#639922', label: 'prob' },
  { key: 'method',     fill: 'rgba(186,117,23,0.18)',   stroke: '#ba7517', dot: '#ba7517', label: 'meth' },
  { key: 'experiment', fill: 'rgba(83,74,183,0.18)',    stroke: '#534ab7', dot: '#534ab7', label: 'expe' },
]

export function RadarChart() {
  const { tree, selectedNodeId } = useQuestStore()
  const node = findNode(tree, selectedNodeId ?? '') ?? tree

  function getScores(comp: string): number[] {
    if (!node) return DIMS.map(() => 0)
    const c = node.state[comp as 'problem' | 'method' | 'experiment']
    if (!c || typeof c !== 'object' || !('scores' in c)) return DIMS.map(() => 0)
    const scores = (c as { scores: Partial<Record<string, number>> }).scores
    return DIMS.map(d => scores[d] ?? 0)
  }

  const allScores = COMP_STYLES.flatMap(c => getScores(c.key))
  const avg = allScores.length ? (allScores.reduce((a, b) => a + b, 0) / allScores.length).toFixed(1) : '—'

  return (
    <div className="bg-surface border border-border rounded-xl overflow-hidden">
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-2.5 border-b border-border">
        <span className="text-[10px] text-text3 uppercase tracking-widest font-medium">15D Radar</span>
        <span className="text-[10px] text-text3">avg {avg}</span>
      </div>

      <div className="px-2 pt-2 pb-1">
        <svg viewBox="0 0 220 210" className="w-full" style={{ maxHeight: 200 }}>
          {/* Grid rings */}
          {[0.25, 0.5, 0.75, 1.0].map((scale, ri) => (
            <polygon
              key={ri}
              points={DIMS.map((_, i) => { const [x,y] = pt(R * scale, i); return `${x},${y}` }).join(' ')}
              fill="none"
              stroke="#e4e8ef"
              strokeWidth={ri === 3 ? 0.8 : 0.5}
            />
          ))}

          {/* Axes */}
          {DIMS.map((_, i) => {
            const [x, y] = pt(R, i)
            return <line key={i} x1={CX} y1={CY} x2={x} y2={y} stroke="#cbd0db" strokeWidth={0.6} />
          })}

          {/* Axis labels */}
          {DIMS.map((_, i) => {
            const [x, y] = pt(R + 14, i)
            return (
              <text key={i} x={x} y={y + 3.5} textAnchor="middle" fill="#9ca3af" fontSize={9} fontFamily="system-ui">
                {LABELS[i]}
              </text>
            )
          })}

          {/* Component polygons */}
          {COMP_STYLES.map(({ key, fill, stroke, dot }) => {
            const scores = getScores(key)
            const hasData = scores.some(s => s > 0)
            if (!hasData) return null
            return (
              <g key={key}>
                <polygon points={polygon(scores)} fill={fill} stroke={stroke} strokeWidth={1.4} strokeLinejoin="round" />
                {scores.map((s, i) => {
                  const [x, y] = pt(R * Math.min(s, 10) / 10, i)
                  return <circle key={i} cx={x} cy={y} r={2.2} fill={dot} />
                })}
              </g>
            )
          })}
        </svg>
      </div>

      {/* Legend */}
      <div className="flex items-center justify-center gap-4 px-4 pb-3">
        {COMP_STYLES.map(({ label, stroke }) => (
          <div key={label} className="flex items-center gap-1.5">
            <div className="w-2 h-2 rounded-sm flex-shrink-0" style={{ background: stroke }} />
            <span className="text-[10px] text-text3">{label}</span>
          </div>
        ))}
      </div>
    </div>
  )
}
