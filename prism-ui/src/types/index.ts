export type ActiveTab = 'P' | 'M' | 'E' | 'T'
export type QuestStatus = 'idle' | 'running' | 'done' | 'error'

export interface Reference {
  citation: string
  relevance: string
}

export interface Scores {
  novelty: number
  feasibility: number
  clarity: number
  grounding: number
  impact: number
}

export interface ComponentData {
  text: string
  rationale: string
  scores: Partial<Scores>
  feedback: Partial<Record<keyof Scores, string>>
  references: Reference[]
  key_challenges: string[]
  technical_steps: string[]
  baselines: string[]
  datasets: string[]
  metrics: string[]
  ablations: string[]
}

export interface TrajectoryMemory {
  last_query: string | null
  problematic_aspects: string[]
  action_count: Record<string, number>
  trajectory_path: string[]
}

export interface NodeMeta {
  uct_scores: Record<string, number>
  trajectory_path: string[]
  depth: number
  parent_id: string | null
}

export interface NodeState {
  research_goal: string
  problem: ComponentData
  method: ComponentData
  experiment: ComponentData
  memory: TrajectoryMemory
}

export interface TreeNode {
  id: string
  prsm_id: string
  timestamp: string
  action: string | null
  visits: number
  value: number
  mean_score: number
  depth: number
  meta: NodeMeta
  state: NodeState
  children: TreeNode[]
}

export interface LiveEvent {
  id: string
  timestamp: string
  kind: string
  detail: string
}

export interface DiscoveryPack {
  p_score: number
  m_score: number
  e_score: number
  avg_score: number
  summary: string
  markdown: string
}
