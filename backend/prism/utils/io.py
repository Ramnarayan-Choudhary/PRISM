"""Quest persistence — one folder per quest under results/."""

from __future__ import annotations

import json
import os
from pathlib import Path


def results_root() -> Path:
    root = Path(os.environ.get("PRISM_RESULTS_DIR", "./results")).resolve()
    root.mkdir(parents=True, exist_ok=True)
    return root


def quest_dir(quest_id: str) -> Path:
    d = results_root() / quest_id
    d.mkdir(parents=True, exist_ok=True)
    return d


def save_quest(quest_id: str, payload: dict) -> Path:
    path = quest_dir(quest_id) / "quest.json"
    path.write_text(json.dumps(payload, indent=2, default=str), encoding="utf-8")
    return path


def load_quest(quest_id: str) -> dict | None:
    path = quest_dir(quest_id) / "quest.json"
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))
