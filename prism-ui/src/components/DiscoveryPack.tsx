import { useQuestStore } from '../store/questStore'

function ScoreTile({ label, score, color }: { label: string; score: number; color: string }) {
  const display = score > 0 ? score.toFixed(1) : '—'
  return (
    <div className="flex flex-col items-center gap-0.5">
      <div className="text-[10px] text-text3 uppercase tracking-wider">{label}</div>
      <div className={`text-[22px] font-medium leading-none ${color}`}>{display}</div>
    </div>
  )
}

export function DiscoveryPack() {
  const { discoveryPack, status } = useQuestStore()

  if (status !== 'done' || !discoveryPack) {
    return (
      <div className="bg-surface border border-border rounded-xl p-4 opacity-40">
        <div className="flex items-center gap-2 mb-3">
          <span className="text-[10px] text-text3 uppercase tracking-wider">Discovery Pack</span>
        </div>
        <div className="text-[12px] text-text3 text-center py-3">Available when quest completes</div>
      </div>
    )
  }

  function copyMd() {
    navigator.clipboard.writeText(discoveryPack!.markdown).catch(() => {})
  }

  function exportMd() {
    const blob = new Blob([discoveryPack!.markdown], { type: 'text/markdown' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url; a.download = 'prism-discovery-pack.md'; a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <div
      className="border rounded-xl overflow-hidden"
      style={{
        borderColor: '#97c459',
        background: 'linear-gradient(180deg, #f0fdf6 0%, #ffffff 100%)',
        animation: 'fadeIn 200ms ease-out',
      }}
    >
      {/* Header */}
      <div className="flex items-center gap-2 px-4 py-3 border-b" style={{ borderColor: '#d4edbe' }}>
        <span className="text-[10px] bg-problem text-white px-2 py-0.5 rounded-full font-medium">★ DISCOVERY</span>
        <span className="text-[12px] font-medium text-text2">Final research idea</span>
      </div>

      {/* Score tiles */}
      <div className="grid grid-cols-3 gap-2 px-4 py-3 border-b" style={{ borderColor: '#e8f5d8' }}>
        <ScoreTile label="P" score={discoveryPack.p_score} color="text-problem" />
        <ScoreTile label="M" score={discoveryPack.m_score} color="text-method" />
        <ScoreTile label="E" score={discoveryPack.e_score} color="text-experiment" />
      </div>

      {/* Summary */}
      <div className="px-4 py-3">
        <p className="text-[11px] text-text2 leading-[1.55]">{discoveryPack.summary}</p>
      </div>

      {/* Buttons */}
      <div className="flex gap-2 px-4 pb-4">
        <button
          onClick={copyMd}
          className="flex-1 text-[12px] text-brand border border-brand/30 rounded-lg py-1.5 hover:bg-brandLight transition-colors"
        >
          Copy MD
        </button>
        <button
          onClick={exportMd}
          className="flex-1 text-[12px] text-white bg-brand rounded-lg py-1.5 hover:opacity-90 transition-opacity"
        >
          Export ↓
        </button>
      </div>
    </div>
  )
}
