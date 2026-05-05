import { Header } from './components/Header'
import { MctsTree } from './components/MctsTree'
import { PmeTabs } from './components/PmePane'
import { DiscoveryPack } from './components/DiscoveryPack'
import { RadarChart } from './components/RadarChart'
import { LiveEventsList } from './components/LiveEventsList'

export default function App() {
  return (
    <div className="h-screen flex flex-col overflow-hidden bg-bg font-sans">
      <Header />

      {/* Main content */}
      <div className="flex flex-1 overflow-hidden gap-0">

        {/* ── LEFT: Main column ─────────────────────────────────── */}
        <div className="flex-1 min-w-0 flex flex-col overflow-hidden p-3 gap-3">
          <MctsTree />
          <PmeTabs />
        </div>

        {/* ── RIGHT: Side column (280px) ────────────────────────── */}
        <div className="w-[280px] flex-shrink-0 flex flex-col gap-3 p-3 overflow-hidden">
          <DiscoveryPack />
          <RadarChart />
          <LiveEventsList />
        </div>

      </div>
    </div>
  )
}
