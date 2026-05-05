import { useEffect, useRef } from 'react'
import { useQuestStore } from '../store/questStore'

const EVENT_COLORS: Record<string, string> = {
  'rollout.start':    '#534ab7',
  'rollout.complete': '#534ab7',
  'rollout.terminal': '#534ab7',
  'evaluate.start':   '#639922',
  'evaluate.complete':'#639922',
  'quest.done':       '#639922',
  'backprop':         '#ba7517',
  'expand.action':    '#185fa5',
  'select':           '#185fa5',
  'init.start':       '#4f46e5',
  'init.complete':    '#4f46e5',
  'error':            '#e24b4a',
  'quest.error':      '#e24b4a',
}

function dotColor(kind: string): string {
  for (const [k, v] of Object.entries(EVENT_COLORS)) {
    if (kind === k || kind.startsWith(k.split('.')[0])) return v
  }
  return '#9ca3af'
}

export function LiveEventsList() {
  const { events } = useQuestStore()
  const topRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    topRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [events.length])

  return (
    <div className="bg-surface border border-border rounded-xl overflow-hidden flex flex-col">
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-2.5 border-b border-border flex-shrink-0">
        <span className="text-[10px] text-text3 uppercase tracking-widest font-medium">Live Events</span>
        <span className="text-[10px] text-text3">{events.length} events</span>
      </div>

      {/* Events */}
      <div className="overflow-y-auto max-h-[200px] px-2 py-1.5 space-y-px">
        <div ref={topRef} />
        {events.length === 0 ? (
          <div className="text-[11px] text-text3 text-center py-4">Waiting for quest to start…</div>
        ) : (
          events.map(ev => (
            <div key={ev.id} className="flex items-start gap-2 px-2 py-1.5 rounded-md hover:bg-bg transition-colors">
              <div
                className="w-1.5 h-1.5 rounded-full flex-shrink-0 mt-[4px]"
                style={{ background: dotColor(ev.kind) }}
              />
              <div className="flex-1 min-w-0">
                <div className="text-[11px] font-medium text-text1 truncate">{ev.kind}</div>
                {ev.detail && (
                  <div className="text-[9px] text-text3 truncate">{ev.detail}</div>
                )}
              </div>
              <div className="text-[9px] text-text3 flex-shrink-0 tabular-nums">{ev.timestamp}</div>
            </div>
          ))
        )}
      </div>
    </div>
  )
}
