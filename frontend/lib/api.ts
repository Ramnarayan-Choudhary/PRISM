const BASE = "/api/backend";

export type QuestSummary = {
  quest_id: string;
  topic: string;
  status: "pending" | "running" | "done" | "error";
  created_at: number;
  completed_at: number | null;
  config: { n_rollouts: number; max_depth: number; c_uct: number };
  root: TreeNodeDTO | null;
  best: NodeSummary | null;
  error?: string | null;
};

export type NodeSummary = {
  prsm_id: string;
  depth: number;
  action: string | null;
  mean_15d: number;
  problem: string;
  method: string;
  experiment: string;
  memory: {
    last_query: string | null;
    problematic_aspects: string[];
    action_count: Record<string, number>;
  };
};

export type ComponentStateDTO = {
  text: string;
  rationale: string;
  scores: Record<string, number>;
  feedback: Record<string, string>;
};

export type TreeNodeDTO = {
  prsm_id: string;
  depth: number;
  visits: number;
  mean_reward: number;
  action: string | null;
  state: {
    prsm_id: string;
    topic: string;
    problem: ComponentStateDTO;
    method: ComponentStateDTO;
    experiment: ComponentStateDTO;
    memory: {
      last_query: string | null;
      problematic_aspects: string[];
      action_count: Record<string, number>;
    };
    meta: {
      depth: number;
      parent_id: string | null;
      action_taken: string | null;
      trajectory_path: string[];
      ucb_scores: Record<string, number>;
    };
  };
  children: TreeNodeDTO[];
};

export async function createQuest(body: {
  topic: string;
  n_rollouts: number;
  max_depth: number;
  c_uct?: number;
}): Promise<{ quest_id: string; status: string }> {
  const res = await fetch(`${BASE}/quests`, {
    method: "POST",
    headers: { "content-type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function getQuest(id: string): Promise<QuestSummary> {
  const res = await fetch(`${BASE}/quests/${id}`, { cache: "no-store" });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function listQuests(): Promise<{ quests: QuestSummary[] }> {
  const res = await fetch(`${BASE}/quests`, { cache: "no-store" });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function getDiscoveryPack(id: string): Promise<string> {
  const res = await fetch(`${BASE}/quests/${id}/pack`, { cache: "no-store" });
  if (!res.ok) throw new Error(await res.text());
  return res.text();
}

export function openEventStream(id: string): EventSource {
  return new EventSource(`${BASE}/quests/${id}/events`);
}
