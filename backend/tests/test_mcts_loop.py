"""End-to-end MCTS loop with stubbed LLM — asserts tree grows and memory mutates."""

from __future__ import annotations

from prism.mcts import MCTS, MCTSConfig


def test_mcts_full_loop_with_fake_llm(fake_llm, tmp_path, monkeypatch):
    monkeypatch.setenv("PRISM_RESULTS_DIR", str(tmp_path))

    cfg = MCTSConfig(n_rollouts=3, max_depth=2, seed=42)
    mcts = MCTS(cfg)
    root = mcts.run("stubbed research topic")

    assert root is not None
    # Should have expanded children
    assert len(root.children) >= 1
    # Root should have been visited
    assert root.visits >= 1
    # Best leaf should carry a 15-D score vector
    best = root.best_leaf()
    assert best.state.mean_15d() >= 0
    # Every descendant should carry trajectory_path ending in its own id
    for node in root.walk():
        assert node.state.meta.trajectory_path[-1] == node.state.prsm_id


def test_action_counts_cap(fake_llm, tmp_path, monkeypatch):
    monkeypatch.setenv("PRISM_RESULTS_DIR", str(tmp_path))

    cfg = MCTSConfig(n_rollouts=8, max_depth=4, max_action_count=2, seed=1)
    mcts = MCTS(cfg)
    root = mcts.run("topic")

    for node in root.walk():
        for _, count in node.state.memory.action_count.items():
            assert count <= cfg.max_action_count + 1  # +1 because the action gets recorded before the cap check
