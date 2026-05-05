import { useEffect } from 'react'
import { io, Socket } from 'socket.io-client'
import { useQuestStore } from '../store/questStore'
import type { LiveEvent, TreeNode, DiscoveryPack } from '../types'

// Singleton socket — connects through the Vite proxy (/socket.io → :5001)
// Using the current window origin avoids all CORS issues.
let _socket: Socket | null = null

function getSocket(): Socket {
  if (!_socket) {
    _socket = io(window.location.origin, {
      path: '/socket.io',
      transports: ['websocket', 'polling'],
      reconnectionAttempts: 5,
    })

    _socket.on('connect', () => {
      console.log('[PRISM] Socket connected:', _socket?.id)
    })
    _socket.on('connect_error', (err) => {
      console.error('[PRISM] Socket connect error:', err.message)
    })
    _socket.on('disconnect', (reason) => {
      console.warn('[PRISM] Socket disconnected:', reason)
    })
  }
  return _socket
}

function hasAllComponents(node: TreeNode): boolean {
  const ps = Object.keys(node.state.problem.scores ?? {}).length
  const ms = Object.keys(node.state.method.scores ?? {}).length
  const es = Object.keys(node.state.experiment.scores ?? {}).length
  return ps > 0 && ms > 0 && es > 0
}

function meanScores(node: TreeNode): number {
  const vals = [
    ...Object.values(node.state.problem.scores ?? {}),
    ...Object.values(node.state.method.scores ?? {}),
    ...Object.values(node.state.experiment.scores ?? {}),
  ] as number[]
  return vals.length ? vals.reduce((a, b) => a + b, 0) / vals.length : 0
}

function collectAll(tree: TreeNode): TreeNode[] {
  const result: TreeNode[] = [tree]
  const stack = [...tree.children]
  while (stack.length) {
    const n = stack.pop()!
    result.push(n)
    stack.push(...n.children)
  }
  return result
}

function bestLeaf(tree: TreeNode): TreeNode {
  const all = collectAll(tree)
  // Prefer nodes with all 3 components scored
  const complete = all.filter(hasAllComponents)
  const pool = complete.length > 0 ? complete : all
  return pool.reduce((best, n) => meanScores(n) > meanScores(best) ? n : best, pool[0])
}

function ts() { return new Date().toTimeString().slice(0, 8) }

export function useQuestSocket() {
  const store = useQuestStore()

  useEffect(() => {
    const socket = getSocket()

    const onCreated = (d: { quest_id: string; topic: string }) => {
      console.log('[PRISM] quest_created', d)
      store.setQuestId(d.quest_id)
      store.setStatus('running')
      store.addEvent({ id: `${Date.now()}`, timestamp: ts(), kind: 'quest.created', detail: `id=${d.quest_id}` })
    }

    const onMctsEvent = (d: Record<string, unknown>) => {
      const parts: string[] = []
      if (typeof d.rollout === 'number')   parts.push(`rollout ${d.rollout}`)
      if (typeof d.action  === 'string')   parts.push(d.action.replace(/_/g, ' '))
      if (typeof d.mean_15d === 'number')  parts.push(`15D avg ${d.mean_15d}`)
      if (typeof d.reward  === 'number')   parts.push(`reward ${d.reward}`)
      if (typeof d.node_id === 'string')   parts.push(`node ${d.node_id}`)
      if (typeof d.error   === 'string')   parts.push(`⚠ ${d.error}`)

      const event: LiveEvent = {
        id: `${Date.now()}-${Math.random()}`,
        timestamp: ts(),
        kind: String(d.kind ?? ''),
        detail: parts.join(' · '),
      }
      store.addEvent(event)

      if (d.tree)  store.setTree(d.tree as TreeNode)
      if (d.node && (d.kind === 'evaluate.complete' || d.kind === 'init.complete')) {
        const n = d.node as TreeNode
        store.setTree({ ...n, children: [] })
        store.setSelectedNodeId(n.id)
      }
    }

    const onDone = (d: { tree: TreeNode; discovery_pack: string; quest_id: string }) => {
      console.log('[PRISM] quest_done')
      store.setStatus('done')
      store.setTree(d.tree)

      const best = bestLeaf(d.tree)
      store.setSelectedNodeId(best.id)

      const ps = Object.values(best.state.problem.scores ?? {}) as number[]
      const ms = Object.values(best.state.method.scores  ?? {}) as number[]
      const es = Object.values(best.state.experiment.scores ?? {}) as number[]
      const avg = (a: number[]) => a.length ? parseFloat((a.reduce((x, y) => x + y, 0) / a.length).toFixed(1)) : 0

      const pack: DiscoveryPack = {
        p_score:   avg(ps),
        m_score:   avg(ms),
        e_score:   avg(es),
        avg_score: avg([...ps, ...ms, ...es]),
        summary:   best.state.problem.text.slice(0, 220) + (best.state.problem.text.length > 220 ? '…' : ''),
        markdown:  d.discovery_pack,
      }
      store.setDiscoveryPack(pack)
      store.addEvent({ id: `${Date.now()}`, timestamp: ts(), kind: 'quest.done', detail: 'Discovery Pack ready' })
    }

    const onError = (d: { error: string }) => {
      console.error('[PRISM] quest_error', d)
      store.setStatus('error')
      store.addEvent({ id: `${Date.now()}`, timestamp: ts(), kind: 'quest.error', detail: d.error ?? 'Unknown error' })
    }

    const onSocketError = (d: { message: string }) => {
      store.addEvent({ id: `${Date.now()}`, timestamp: ts(), kind: 'socket.error', detail: d.message ?? '' })
    }

    socket.on('quest_created', onCreated)
    socket.on('mcts_event',    onMctsEvent)
    socket.on('quest_done',    onDone)
    socket.on('quest_error',   onError)
    socket.on('error',         onSocketError)

    return () => {
      socket.off('quest_created', onCreated)
      socket.off('mcts_event',    onMctsEvent)
      socket.off('quest_done',    onDone)
      socket.off('quest_error',   onError)
      socket.off('error',         onSocketError)
    }
  }, []) // eslint-disable-line react-hooks/exhaustive-deps

  function startQuest(topic: string, rollouts: number, depth: number) {
    if (!topic.trim()) return
    store.reset()
    store.setTopic(topic)

    const socket = getSocket()

    if (!socket.connected) {
      store.addEvent({ id: `${Date.now()}`, timestamp: ts(), kind: 'connecting…', detail: 'Waiting for socket connection' })
      socket.once('connect', () => {
        socket.emit('start_quest', { topic, n_rollouts: rollouts, max_depth: depth })
        store.setStatus('running')
      })
    } else {
      socket.emit('start_quest', { topic, n_rollouts: rollouts, max_depth: depth })
      store.setStatus('running')
    }
  }

  return { startQuest }
}
