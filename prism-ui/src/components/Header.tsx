import { useQuestStore } from '../store/questStore'
import { useQuestSocket } from '../hooks/useQuestSocket'

const statusConfig = {
  idle:    { label: 'idle',      cls: 'bg-surface text-text3 border-border' },
  running: { label: 'running…',  cls: 'bg-amber-50 text-method border border-method/30' },
  done:    { label: 'done ✓',    cls: 'bg-problemBg text-problem border border-problem/30' },
  error:   { label: 'error',     cls: 'bg-red-50 text-scoreLow border border-scoreLow/30' },
}

export function Header() {
  const { topic, rollouts, depth, status, setTopic, setRollouts, setDepth } = useQuestStore()
  const { startQuest } = useQuestSocket()
  const s = statusConfig[status]

  return (
    <header className="h-[58px] bg-surface border-b border-border flex items-center gap-3 px-5 flex-shrink-0 z-10" style={{ boxShadow: '0 1px 3px rgba(0,0,0,0.05)' }}>
      {/* Brand */}
      <div className="flex-shrink-0">
        <div className="text-[18px] font-medium text-brand leading-none tracking-wide">PRISM</div>
        <div className="text-[9px] text-text3 mt-0.5 leading-none">Progressive Research Ideation via Structured MCTS</div>
      </div>

      <div className="w-px h-7 bg-border flex-shrink-0" />

      {/* Topic input */}
      <input
        className="flex-1 min-w-0 bg-bg border border-border rounded-lg px-3 py-[7px] text-[13px] text-text1 placeholder:text-text3 focus:outline-none focus:border-brand focus:ring-2 focus:ring-brand/10 transition-all"
        placeholder="Enter a research topic to begin discovery…"
        value={topic}
        onChange={e => setTopic(e.target.value)}
        onKeyDown={e => e.key === 'Enter' && status !== 'running' && startQuest(topic, rollouts, depth)}
      />

      {/* Rollouts */}
      <div className="flex items-center gap-1.5 flex-shrink-0">
        <span className="text-[10px] text-text3 uppercase tracking-wide">Rollouts</span>
        <input
          type="number" min={1} max={16}
          value={rollouts}
          onChange={e => setRollouts(Number(e.target.value))}
          className="w-12 text-center bg-bg border border-border rounded-md px-1 py-[5px] text-[13px] text-text1 focus:outline-none focus:border-brand"
        />
      </div>

      {/* Depth */}
      <div className="flex items-center gap-1.5 flex-shrink-0">
        <span className="text-[10px] text-text3 uppercase tracking-wide">Depth</span>
        <input
          type="number" min={1} max={8}
          value={depth}
          onChange={e => setDepth(Number(e.target.value))}
          className="w-12 text-center bg-bg border border-border rounded-md px-1 py-[5px] text-[13px] text-text1 focus:outline-none focus:border-brand"
        />
      </div>

      {/* Start button */}
      <button
        onClick={() => startQuest(topic, rollouts, depth)}
        disabled={status === 'running' || !topic.trim()}
        className="flex-shrink-0 bg-brand text-white text-[13px] font-medium px-4 py-[7px] rounded-lg disabled:opacity-40 disabled:cursor-not-allowed hover:opacity-90 active:scale-95 transition-all"
      >
        {status === 'running' ? '⏳ Running…' : '▶ Start Quest'}
      </button>

      {/* Status badge */}
      <span className={`flex-shrink-0 text-[11px] font-medium px-3 py-1 rounded-full border ${s.cls} ${status === 'running' ? 'animate-pulse' : ''}`}>
        {s.label}
      </span>
    </header>
  )
}
