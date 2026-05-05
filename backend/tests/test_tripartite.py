"""Schema + trajectory-memory invariants."""

from __future__ import annotations

from prism.state import (
    ComponentState,
    TrajectoryMemory,
    TripartiteObject,
    new_tripartite,
)


def test_tripartite_schema_defaults():
    obj = new_tripartite("quantum neural networks")
    assert obj.topic == "quantum neural networks"
    assert obj.prsm_id.startswith("prsm_")
    assert obj.meta.depth == 0
    assert obj.meta.trajectory_path == [obj.prsm_id]
    assert obj.problem.is_empty()
    assert obj.method.is_empty()
    assert obj.experiment.is_empty()
    assert obj.mean_15d() == 0.0


def test_child_inherits_memory():
    parent = new_tripartite("topic")
    parent.memory.record_query("a b c")
    parent.memory.record_problem("method", "grounding")
    parent.memory.record_action("refine_method")

    child = new_tripartite("topic", parent=parent, action="refine_experiment")
    assert child.meta.depth == 1
    assert child.meta.parent_id == parent.prsm_id
    assert child.meta.action_taken == "refine_experiment"
    assert child.memory.last_query == "a b c"
    assert "method.grounding" in child.memory.problematic_aspects
    # memory is a deep copy — mutating the child must not touch the parent
    child.memory.record_query("different")
    assert parent.memory.last_query == "a b c"


def test_problematic_aspects_fifo_bound():
    mem = TrajectoryMemory()
    for i in range(20):
        mem.record_problem("method", f"dim{i}")
    assert len(mem.problematic_aspects) <= 8


def test_duplicate_query_detection():
    mem = TrajectoryMemory()
    mem.record_query("hello world")
    assert mem.is_duplicate_query("hello world")
    assert mem.is_duplicate_query("  hello world ")
    assert not mem.is_duplicate_query("hello planet")


def test_fifteen_d_vector_shape():
    obj = TripartiteObject()
    obj.problem = ComponentState(text="p")
    obj.method = ComponentState(text="m")
    obj.experiment = ComponentState(text="e")
    for comp in ("problem", "method", "experiment"):
        obj.component(comp).scores = {
            "novelty": 8,
            "feasibility": 7,
            "clarity": 9,
            "grounding": 6,
            "impact": 8,
        }
    vec = obj.fifteen_d_vector()
    assert len(vec) == 15
    assert obj.mean_15d() > 7.0
    assert 0.0 <= obj.reward() <= 1.0
