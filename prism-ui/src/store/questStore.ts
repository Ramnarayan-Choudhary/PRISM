import { create } from 'zustand'
import type { ActiveTab, QuestStatus, TreeNode, LiveEvent, DiscoveryPack } from '../types'
import { MOCK_TREE, MOCK_EVENTS, MOCK_PACK } from '../lib/mockData'

const USE_MOCK = (import.meta as unknown as { env: Record<string, string> }).env.VITE_USE_MOCK === 'true'

interface QuestStore {
  status: QuestStatus
  topic: string
  rollouts: number
  depth: number
  tree: TreeNode | null
  selectedNodeId: string | null
  activeTab: ActiveTab
  events: LiveEvent[]
  discoveryPack: DiscoveryPack | null
  questId: string | null

  setTopic: (t: string) => void
  setRollouts: (n: number) => void
  setDepth: (n: number) => void
  setStatus: (s: QuestStatus) => void
  setTree: (t: TreeNode) => void
  setSelectedNodeId: (id: string) => void
  setActiveTab: (tab: ActiveTab) => void
  addEvent: (e: LiveEvent) => void
  setDiscoveryPack: (p: DiscoveryPack) => void
  setQuestId: (id: string) => void
  reset: () => void
}

export const useQuestStore = create<QuestStore>((set) => ({
  status:          USE_MOCK ? 'done'       : 'idle',
  topic:           USE_MOCK ? 'Improving factual consistency in large language models for long-form scientific text generation' : '',
  rollouts:        4,
  depth:           3,
  tree:            USE_MOCK ? MOCK_TREE    : null,
  selectedNodeId:  USE_MOCK ? 'root01'    : null,
  activeTab:       'P',
  events:          USE_MOCK ? MOCK_EVENTS  : [],
  discoveryPack:   USE_MOCK ? MOCK_PACK   : null,
  questId:         null,

  setTopic:         (topic)           => set({ topic }),
  setRollouts:      (rollouts)        => set({ rollouts }),
  setDepth:         (depth)           => set({ depth }),
  setStatus:        (status)          => set({ status }),
  setTree:          (tree)            => set({ tree }),
  setSelectedNodeId:(selectedNodeId)  => set({ selectedNodeId }),
  setActiveTab:     (activeTab)       => set({ activeTab }),
  addEvent:         (e)               => set((s) => ({ events: [e, ...s.events].slice(0, 100) })),
  setDiscoveryPack: (discoveryPack)   => set({ discoveryPack }),
  setQuestId:       (questId)         => set({ questId }),
  reset: () => set({
    status: 'idle', tree: null, selectedNodeId: null,
    events: [], discoveryPack: null, questId: null, activeTab: 'P',
  }),
}))

export function findNode(tree: TreeNode | null, id: string): TreeNode | null {
  if (!tree) return null
  if (tree.id === id) return tree
  for (const c of tree.children) {
    const found = findNode(c, id)
    if (found) return found
  }
  return null
}

export function collectNodes(tree: TreeNode | null): TreeNode[] {
  if (!tree) return []
  const result: TreeNode[] = [tree]
  for (const c of tree.children) result.push(...collectNodes(c))
  return result
}
