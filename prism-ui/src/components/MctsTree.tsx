import { useQuestStore, findNode, collectNodes } from '../store/questStore'
import type { TreeNode } from '../types'

function scoreColor(s: number) {
  if (s >= 8) return { bar: 'bg-problem', pill: 'bg-problemBg text-scoreHigh', text: 'text-scoreHigh' }
  if (s >= 5) return { bar: 'bg-method',  pill: 'bg-methodBg text-scoreMid',   text: 'text-scoreMid' }
  return           { bar: 'bg-scoreLow',  pill: 'bg-scoreLowBg text-scoreLow', text: 'text-scoreLow' }
}

function actionLabel(action: string | null): string {
  if (!action) return 'init'
  return action.replace(/_/g, ' ')
}

function NodeCard({ node, selected, onClick }: { node: TreeNode; selected: boolean; onClick: () => void }) {
  const c = scoreColor(node.mean_score)
  return (
    <button
      onClick={onClick}
      className={`relative flex-1 min-w-[130px] max-w-[180px] rounded-lg border-[0.5px] text-left transition-all hover:border-brand/40 ${
        selected ? 'border-brand bg-brandLight' : 'bg-surface border-border'
      }`}
      style={{ padding: '8px 10px 8px 14px' }}
    >
      {/* Left accent bar */}
      <div className={`absolute left-0 top-0 bottom-0 w-[3px] rounded-l-lg ${c.bar}`} />

      <div className="flex items-center justify-between gap-1">
        <span className="text-[11px] font-medium text-text1 truncate">{actionLabel(node.action)}</span>
        <span className={`text-[10px] font-medium px-1.5 py-0.5 rounded-full flex-shrink-0 ${c.pill}`}>
          {node.mean_score.toFixed(1)}
        </span>
      </div>
      <div className="text-[9px] text-text3 mt-1">
        d{node.depth} · v{node.visits}
      </div>
    </button>
  )
}

export function MctsTree() {
  const { tree, selectedNodeId, setSelectedNodeId } = useQuestStore()

  if (!tree) {
    return (
      <div className="bg-surface border border-border rounded-xl p-4 mb-3">
        <div className="text-[10px] text-text3 uppercase tracking-widest mb-3">MCTS Tree</div>
        <div className="text-[12px] text-text3 text-center py-4">Start a quest to see the MCTS tree</div>
      </div>
    )
  }

  const allNodes = collectNodes(tree)
  const selected = selectedNodeId ? findNode(tree, selectedNodeId) : tree

  // Build a simple flattened display: sort by depth then by position
  // For a clean horizontal layout, show nodes level by level
  const levels: TreeNode[][] = []
  const queue: Array<{ node: TreeNode; level: number }> = [{ node: tree, level: 0 }]
  while (queue.length) {
    const { node, level } = queue.shift()!
    if (!levels[level]) levels[level] = []
    levels[level].push(node)
    node.children.forEach(c => queue.push({ node: c, level: level + 1 }))
  }

  // Flatten for horizontal display with arrows
  const flat: Array<TreeNode | 'arrow'> = []
  allNodes.forEach((n, i) => {
    flat.push(n)
    if (i < allNodes.length - 1) flat.push('arrow')
  })

  const best = allNodes.reduce((b, n) => n.mean_score > b.mean_score ? n : b, tree)

  return (
    <div className="bg-surface border border-border rounded-xl mb-3 overflow-hidden">
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-2.5 border-b border-border">
        <div className="flex items-center gap-3">
          <span className="text-[10px] text-text3 uppercase tracking-widest font-medium">MCTS Tree</span>
          <span className="text-[10px] text-text3">{allNodes.length} nodes · best {best.mean_score.toFixed(1)}</span>
        </div>
        <span className="text-[9px] text-text3">d = depth · v = visits</span>
      </div>

      {/* Node strip */}
      <div className="flex items-center gap-2 px-3 py-3 overflow-x-auto">
        {allNodes.map((node, i) => (
          <div key={node.id} className="flex items-center gap-2 flex-shrink-0">
            {i > 0 && <span className="text-text3 text-[11px]">→</span>}
            <NodeCard
              node={node}
              selected={node.id === selectedNodeId}
              onClick={() => setSelectedNodeId(node.id)}
            />
          </div>
        ))}
      </div>

      {/* Info bar */}
      {selected && (
        <div className="px-4 py-2 border-t border-border bg-brandLight/40 flex items-center gap-2">
          <span className="text-[10px] text-brand/60">ℹ</span>
          <span className="text-[10px] text-brand/70">
            Selected: <span className="font-medium">{actionLabel(selected.action)}</span>
            {' '}· depth {selected.depth}, visited {selected.visits} {selected.visits === 1 ? 'time' : 'times'}
            {' '}· click any node to view its P/M/E content below
          </span>
        </div>
      )}
    </div>
  )
}
