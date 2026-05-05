"""PRISM Flask server — run with: python app.py"""
from __future__ import annotations

import json
import os
import threading
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request
from flask_socketio import SocketIO, emit

load_dotenv()

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("FLASK_SECRET_KEY", "prism-secret")
socketio = SocketIO(
    app,
    cors_allowed_origins="*",
    async_mode="threading",
    logger=True,
    engineio_logger=False,
)

RESULTS_DIR = Path("results")
RESULTS_DIR.mkdir(exist_ok=True)

# In-memory quest store: quest_id -> {status, topic, tree_json}
quests: dict[str, dict] = {}
_lock = threading.Lock()


# ─── HTTP routes ──────────────────────────────────────────────────────────────

@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/quests", methods=["GET"])
def list_quests():
    with _lock:
        return jsonify([
            {"quest_id": qid, "topic": q["topic"], "status": q["status"]}
            for qid, q in quests.items()
        ])


@app.route("/api/quests/<quest_id>", methods=["GET"])
def get_quest(quest_id: str):
    with _lock:
        q = quests.get(quest_id)
    if not q:
        return jsonify({"error": "not found"}), 404
    return jsonify(q)


@app.route("/api/quests/<quest_id>/pack", methods=["GET"])
def get_pack(quest_id: str):
    path = RESULTS_DIR / quest_id / "discovery_pack.md"
    if not path.exists():
        return jsonify({"error": "pack not ready"}), 404
    return jsonify({"markdown": path.read_text()})


# ─── Socket.IO events ─────────────────────────────────────────────────────────

@socketio.on("connect")
def handle_connect():
    print(f"  [socket] client connected: {request.sid}")

@socketio.on("disconnect")
def handle_disconnect():
    print(f"  [socket] client disconnected: {request.sid}")

@socketio.on("start_quest")
def handle_start_quest(data: dict):
    topic = (data.get("topic") or "").strip()
    n_rollouts = int(data.get("n_rollouts", 4))
    max_depth = int(data.get("max_depth", 3))

    if not topic:
        emit("error", {"message": "Topic is required"})
        return

    import uuid
    quest_id = str(uuid.uuid4())[:8]
    with _lock:
        quests[quest_id] = {"quest_id": quest_id, "topic": topic, "status": "running", "tree": None}

    emit("quest_created", {"quest_id": quest_id, "topic": topic})

    # Run MCTS in a background thread so Socket.IO stays responsive
    def run():
        from src.mcts.tree import MCTS
        mcts = MCTS(n_rollouts=n_rollouts, max_depth=max_depth)

        def emit_event(event: str, payload: dict):
            payload["quest_id"] = quest_id
            socketio.emit(event, payload)

        try:
            root = mcts.run(topic, emit=emit_event)
            tree_json = root.to_json()
            best = root.best_leaf()
            pack = _build_discovery_pack(topic, best.state)
            pack_dir = RESULTS_DIR / quest_id
            pack_dir.mkdir(parents=True, exist_ok=True)
            (pack_dir / "discovery_pack.md").write_text(pack)
            (pack_dir / "tree.json").write_text(json.dumps(tree_json, indent=2))
            with _lock:
                quests[quest_id].update({"status": "done", "tree": tree_json})
            socketio.emit("quest_done", {
                "quest_id": quest_id,
                "tree": tree_json,
                "discovery_pack": pack,
            })
        except Exception as exc:
            with _lock:
                quests[quest_id]["status"] = "error"
            socketio.emit("quest_error", {"quest_id": quest_id, "error": str(exc)})

    thread = threading.Thread(target=run, daemon=True)
    thread.start()


# ─── Discovery Pack ───────────────────────────────────────────────────────────

def _build_discovery_pack(topic: str, state: dict) -> str:
    p = state.get("problem", {})
    m = state.get("method", {})
    e = state.get("experiment", {})

    def fmt_scores(scores: dict) -> str:
        if not scores:
            return "N/A"
        return " | ".join(f"{k}: {v}/10" for k, v in scores.items())

    def fmt_refs(refs: list) -> str:
        if not refs:
            return "_None retrieved_"
        return "\n".join(
            f"- **{r.get('citation','?')}**"
            + (f"\n  _{r.get('relevance','')}_" if r.get("relevance") else "")
            for r in refs
        )

    def fmt_list(items: list, prefix: str = "- ") -> str:
        return "\n".join(prefix + str(i) for i in items) if items else "_None_"

    lines = [
        "# PRISM Discovery Pack",
        f"**Topic:** {topic}\n",
        "---",
        "## [P] Problem Statement\n",
        (p.get("text") or "_not generated_"),
        f"\n**Rationale:** {p.get('rationale','')}\n",
        f"**15D Scores:** {fmt_scores(p.get('scores', {}))}\n",
    ]

    if p.get("key_challenges"):
        lines += ["\n**Key Challenges:**", fmt_list(p["key_challenges"]), ""]

    if p.get("references"):
        lines += ["\n**References:**", fmt_refs(p["references"]), ""]

    lines += [
        "---",
        "## [M] Methodology\n",
        (m.get("text") or "_not generated_"),
        f"\n**Rationale:** {m.get('rationale','')}\n",
        f"**15D Scores:** {fmt_scores(m.get('scores', {}))}\n",
    ]

    if m.get("technical_steps"):
        lines += ["\n**Technical Steps:**",
                  "\n".join(f"{i+1}. {s}" for i, s in enumerate(m["technical_steps"])), ""]

    if m.get("baselines"):
        lines += ["\n**Baselines to Compare:**", fmt_list(m["baselines"]), ""]

    if m.get("references"):
        lines += ["\n**References:**", fmt_refs(m["references"]), ""]

    lines += [
        "---",
        "## [E] Experiment Design\n",
        (e.get("text") or "_not generated_"),
        f"\n**Rationale:** {e.get('rationale','')}\n",
        f"**15D Scores:** {fmt_scores(e.get('scores', {}))}\n",
    ]

    if e.get("datasets"):
        lines += ["\n**Datasets:**", fmt_list(e["datasets"]), ""]

    if e.get("metrics"):
        lines += ["\n**Metrics:**", fmt_list(e["metrics"]), ""]

    if e.get("ablations"):
        lines += ["\n**Ablation Studies:**", fmt_list(e["ablations"]), ""]

    if e.get("references"):
        lines += ["\n**References:**", fmt_refs(e["references"]), ""]

    return "\n".join(lines)


# ─── Main ─────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    host = os.environ.get("PRISM_HOST", "127.0.0.1")
    port = int(os.environ.get("PRISM_PORT", 5001))
    print(f"\n  PRISM running at  http://{host}:{port}\n")
    socketio.run(app, host=host, port=port, debug=False, allow_unsafe_werkzeug=True)
