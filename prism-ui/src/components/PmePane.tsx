import { useQuestStore, findNode } from '../store/questStore'
import type { ComponentData, ActiveTab } from '../types'

const SCORE_KEYS = ['novelty', 'feasibility', 'clarity', 'grounding', 'impact'] as const
const SCORE_LABELS = { novelty: 'nov', feasibility: 'fea', clarity: 'cla', grounding: 'gro', impact: 'imp' }

function scorePill(dim: string, val: number) {
  const cls = val >= 8
    ? 'bg-scoreHighBg text-scoreHigh'
    : val >= 5
    ? 'bg-scoreMidBg text-scoreMid'
    : 'bg-scoreLowBg text-scoreLow'
  const lbl = SCORE_LABELS[dim as keyof typeof SCORE_LABELS] ?? dim.slice(0, 3)
  return (
    <span key={dim} className={`inline-flex items-center gap-1 text-[10px] font-medium px-2 py-0.5 rounded-full ${cls}`}>
      <span className="opacity-70">{lbl}</span>
      <span>{val}</span>
    </span>
  )
}

function meanOf(scores: Partial<Record<string, number>>): string {
  const vals = Object.values(scores).filter((v): v is number => typeof v === 'number')
  return vals.length ? (vals.reduce((a, b) => a + b, 0) / vals.length).toFixed(1) : '—'
}

function meanColor(mean: string): string {
  const v = parseFloat(mean)
  if (isNaN(v)) return 'text-text3 border-border'
  if (v >= 8) return 'text-scoreHigh border-scoreHigh/40'
  if (v >= 5) return 'text-scoreMid border-scoreMid/40'
  return 'text-scoreLow border-scoreLow/40'
}

function CollapsibleSection({ title, count, defaultOpen, children }: {
  title: string; count?: number; defaultOpen?: boolean; children: React.ReactNode
}) {
  return (
    <details open={defaultOpen} className="border-t border-border/60">
      <summary className="flex items-center justify-between py-2.5 cursor-pointer select-none list-none">
        <span className="text-[12px] font-medium text-text2">{title}</span>
        {count !== undefined && <span className="text-[10px] text-text3 mr-1">({count})</span>}
      </summary>
      <div className="pb-3 pt-1">{children}</div>
    </details>
  )
}

function ComponentView({ comp, tabColor }: { comp: ComponentData; tabColor: string }) {
  const mean = meanOf(comp.scores as Record<string, number>)
  const mc = meanColor(mean)

  return (
    <div className={`flex-1 overflow-y-auto max-h-[460px] border-l-[3px] ${tabColor}`} style={{ padding: '16px 18px' }}>
      {/* Scores row */}
      {Object.keys(comp.scores).length > 0 && (
        <div className="flex items-center gap-2 flex-wrap mb-4">
          <span className={`text-[12px] font-medium border rounded-full px-2.5 py-0.5 ${mc}`}>
            {mean} / 10
          </span>
          {SCORE_KEYS.map(k => comp.scores[k] != null ? scorePill(k, comp.scores[k]!) : null)}
        </div>
      )}

      {/* Body text */}
      {comp.text && (
        <p className="text-[13px] text-text1 leading-[1.65] whitespace-pre-wrap mb-4">{comp.text}</p>
      )}

      {/* Rationale */}
      {comp.rationale && (
        <div className="mb-4 pl-3 py-2.5 pr-3 rounded-r-lg" style={{ background: '#fafbff', borderLeft: '2px solid #4f46e5' }}>
          <div className="text-[10px] text-brand uppercase tracking-wider mb-1.5">Rationale</div>
          <p className="text-[12px] text-text2 leading-[1.55] whitespace-pre-wrap">{comp.rationale}</p>
        </div>
      )}

      {/* Key Challenges (P) */}
      {comp.key_challenges?.length > 0 && (
        <CollapsibleSection title="Key challenges" count={comp.key_challenges.length} defaultOpen>
          <ul className="space-y-1.5">
            {comp.key_challenges.map((c, i) => (
              <li key={i} className="text-[12px] text-text2 leading-relaxed flex gap-2">
                <span className="text-text3 flex-shrink-0">•</span><span>{c}</span>
              </li>
            ))}
          </ul>
        </CollapsibleSection>
      )}

      {/* Technical Steps (M) */}
      {comp.technical_steps?.length > 0 && (
        <CollapsibleSection title="Technical steps" count={comp.technical_steps.length} defaultOpen>
          <ol className="space-y-1.5 list-none">
            {comp.technical_steps.map((s, i) => (
              <li key={i} className="text-[12px] text-text2 leading-relaxed flex gap-2">
                <span className="text-text3 flex-shrink-0 font-medium">{i + 1}.</span><span>{s}</span>
              </li>
            ))}
          </ol>
        </CollapsibleSection>
      )}

      {/* Baselines (M) */}
      {comp.baselines?.length > 0 && (
        <CollapsibleSection title="Baselines" count={comp.baselines.length}>
          <div className="flex flex-wrap gap-1.5">
            {comp.baselines.map((b, i) => (
              <span key={i} className="text-[11px] bg-bg border border-border text-text2 px-2 py-0.5 rounded-md">{b}</span>
            ))}
          </div>
        </CollapsibleSection>
      )}

      {/* Datasets (E) */}
      {comp.datasets?.length > 0 && (
        <CollapsibleSection title="Datasets" count={comp.datasets.length} defaultOpen>
          <ul className="space-y-1.5">
            {comp.datasets.map((d, i) => (
              <li key={i} className="text-[12px] text-text2 leading-relaxed flex gap-2">
                <span className="text-text3 flex-shrink-0">•</span><span>{d}</span>
              </li>
            ))}
          </ul>
        </CollapsibleSection>
      )}

      {/* Metrics (E) */}
      {comp.metrics?.length > 0 && (
        <CollapsibleSection title="Metrics" count={comp.metrics.length}>
          <div className="flex flex-wrap gap-1.5">
            {comp.metrics.map((m, i) => (
              <span key={i} className="text-[11px] bg-bg border border-border text-text2 px-2 py-0.5 rounded-md">{m}</span>
            ))}
          </div>
        </CollapsibleSection>
      )}

      {/* Ablations (E) */}
      {comp.ablations?.length > 0 && (
        <CollapsibleSection title="Ablation studies" count={comp.ablations.length}>
          <ul className="space-y-1.5">
            {comp.ablations.map((a, i) => (
              <li key={i} className="text-[12px] text-text2 leading-relaxed flex gap-2">
                <span className="text-text3 flex-shrink-0">•</span><span>{a}</span>
              </li>
            ))}
          </ul>
        </CollapsibleSection>
      )}

      {/* References */}
      {comp.references?.length > 0 && (
        <CollapsibleSection title="References" count={comp.references.length}>
          <div className="space-y-2">
            {comp.references.map((r, i) => (
              <div key={i} className="bg-bg rounded-md px-3 py-2.5 border-l-2 border-border2">
                <div className="text-[12px] font-medium text-text1 leading-snug">{r.citation}</div>
                {r.relevance && <div className="text-[11px] text-text3 mt-1 leading-relaxed">{r.relevance}</div>}
              </div>
            ))}
          </div>
        </CollapsibleSection>
      )}
    </div>
  )
}

function TrajectoryView({ node }: { node: ReturnType<typeof findNode> }) {
  if (!node) return <div className="p-4 text-[12px] text-text3">No node selected.</div>
  const mem = node.state.memory
  return (
    <div className="flex-1 overflow-y-auto max-h-[460px] p-4 border-l-[3px] border-text3/20 space-y-4">
      <div>
        <div className="text-[10px] text-text3 uppercase tracking-wider mb-1.5">Last retrieval query</div>
        <div className="text-[12px] text-text2">{mem.last_query || '—'}</div>
      </div>
      <div>
        <div className="text-[10px] text-text3 uppercase tracking-wider mb-1.5">Problematic dimensions</div>
        <div className="flex flex-wrap gap-1.5">
          {mem.problematic_aspects.length
            ? mem.problematic_aspects.map(p => (
                <span key={p} className="text-[11px] bg-scoreLowBg text-scoreLow border border-scoreLow/20 px-2 py-0.5 rounded-md">{p}</span>
              ))
            : <span className="text-[12px] text-text3">none</span>}
        </div>
      </div>
      <div>
        <div className="text-[10px] text-text3 uppercase tracking-wider mb-1.5">Action counts</div>
        <div className="flex flex-wrap gap-1.5">
          {Object.entries(mem.action_count).length
            ? Object.entries(mem.action_count).map(([k, v]) => (
                <span key={k} className="text-[11px] bg-bg border border-border text-text2 px-2 py-0.5 rounded-md">
                  {k.replace(/_/g, ' ')} ×{v}
                </span>
              ))
            : <span className="text-[12px] text-text3">none</span>}
        </div>
      </div>
      <div>
        <div className="text-[10px] text-text3 uppercase tracking-wider mb-1.5">Rationale</div>
        <div className="pl-3 py-2 pr-3" style={{ background: '#fafbff', borderLeft: '2px solid #4f46e5', borderRadius: '0 6px 6px 0' }}>
          <div className="text-[10px] text-brand uppercase tracking-wider mb-1">RATIONALE</div>
          <p className="text-[12px] text-text2 leading-relaxed">
            Surfacing what the search already knows prevents thrashing on the same low-scoring dimensions.
          </p>
        </div>
      </div>
      {mem.trajectory_path.length > 0 && (
        <div>
          <div className="text-[10px] text-text3 uppercase tracking-wider mb-1.5">Trajectory path</div>
          <div className="text-[11px] text-text3 font-mono break-all">{mem.trajectory_path.join(' → ')}</div>
        </div>
      )}
      {mem.last_query && (
        <div>
          <div className="text-[10px] text-text3 uppercase tracking-wider mb-1.5">Retrieved query</div>
          <div className="text-[12px] text-text2">"{mem.last_query}"</div>
        </div>
      )}
    </div>
  )
}

const TAB_CONFIG: Array<{
  id: ActiveTab; label: string
  activeCls: string; borderCls: string; sectionLabel: string; title: string
}> = [
  { id: 'P', label: '[P] Problem',    activeCls: 'bg-problemBg text-problemFg', borderCls: 'border-problem',    sectionLabel: 'Problem statement',    title: 'Problem statement' },
  { id: 'M', label: '[M] Method',     activeCls: 'bg-methodBg text-methodFg',   borderCls: 'border-method',     sectionLabel: 'Research methodology', title: 'Research methodology' },
  { id: 'E', label: '[E] Experiment', activeCls: 'bg-experimentBg text-experimentFg', borderCls: 'border-experiment', sectionLabel: 'Experiment design', title: 'Experiment design' },
  { id: 'T', label: 'Trajectory',     activeCls: 'bg-bg text-text2',           borderCls: 'border-text3/30',   sectionLabel: 'Trajectory memory',    title: 'Trajectory memory' },
]

export function PmeTabs() {
  const { activeTab, setActiveTab, selectedNodeId, tree } = useQuestStore()
  const node = findNode(tree, selectedNodeId ?? '')
  const tab = TAB_CONFIG.find(t => t.id === activeTab)!

  const comp = activeTab === 'P' ? node?.state.problem
    : activeTab === 'M' ? node?.state.method
    : activeTab === 'E' ? node?.state.experiment
    : null

  return (
    <div className="bg-surface border border-border rounded-xl overflow-hidden flex flex-col">
      {/* Tab strip */}
      <div className="flex items-center gap-1 p-1 border-b border-border bg-surface">
        {TAB_CONFIG.map(t => (
          <button
            key={t.id}
            onClick={() => setActiveTab(t.id)}
            className={`px-3 py-1.5 rounded-md text-[12px] font-medium transition-all ${
              activeTab === t.id ? t.activeCls : 'text-text3 hover:text-text2 hover:bg-bg'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {/* Pane */}
      {!node ? (
        <div className="p-6 text-[12px] text-text3 text-center">Select a node from the tree above to view its content.</div>
      ) : activeTab === 'T' ? (
        <TrajectoryView node={node} />
      ) : comp ? (
        <ComponentView comp={comp} tabColor={tab.borderCls} />
      ) : (
        <div className="p-6 text-[12px] text-text3 text-center">No content yet for this component.</div>
      )}
    </div>
  )
}
