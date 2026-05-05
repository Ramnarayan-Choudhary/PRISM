"""Quest — one end-to-end PRISM run.

Takes a seed topic, executes the MCTS loop, writes artifacts under
results/<quest_id>/, and returns a Quest object that the server can poll.
"""

from __future__ import annotations

import threading
import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path

from prism.mcts import MCTS, MCTSConfig, PRISMNode
from prism.pipeline.discovery_pack import build_discovery_pack
from prism.utils.io import quest_dir, save_quest
from prism.utils.logger import EventLogger, get_logger

log = get_logger()


class QuestStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    DONE = "done"
    ERROR = "error"


@dataclass
class Quest:
    quest_id: str
    topic: str
    cfg: MCTSConfig
    status: QuestStatus = QuestStatus.PENDING
    error: str | None = None
    root: PRISMNode | None = None
    events_path: Path = field(default_factory=Path)
    created_at: float = field(default_factory=time.time)
    completed_at: float | None = None

    @property
    def events(self) -> EventLogger:
        return EventLogger(self.events_path)

    def summary(self) -> dict:
        best = self.root.best_leaf() if self.root else None
        return {
            "quest_id": self.quest_id,
            "topic": self.topic,
            "status": self.status.value,
            "error": self.error,
            "created_at": self.created_at,
            "completed_at": self.completed_at,
            "config": {
                "n_rollouts": self.cfg.n_rollouts,
                "max_depth": self.cfg.max_depth,
                "c_uct": self.cfg.c_uct,
            },
            "root": self.root.to_dict() if self.root else None,
            "best": best.state.summary() if best else None,
        }

    def persist(self) -> None:
        save_quest(self.quest_id, self.summary())


def _new_quest_id(topic: str) -> str:
    slug = "".join(ch if ch.isalnum() else "-" for ch in topic.lower()).strip("-")
    slug = slug[:24] or "quest"
    return f"{slug}-{uuid.uuid4().hex[:6]}"


def run_quest(
    topic: str,
    cfg: MCTSConfig | None = None,
    quest_id: str | None = None,
) -> Quest:
    cfg = cfg or MCTSConfig()
    quest_id = quest_id or _new_quest_id(topic)
    qdir = quest_dir(quest_id)
    events_path = qdir / "events.ndjson"
    quest = Quest(quest_id=quest_id, topic=topic, cfg=cfg, events_path=events_path)
    quest.persist()

    try:
        quest.status = QuestStatus.RUNNING
        quest.persist()
        event_logger = EventLogger(events_path)
        event_logger.emit("quest.start", {"quest_id": quest_id, "topic": topic})

        mcts = MCTS(cfg, event_logger=event_logger)
        quest.root = mcts.run(topic)
        quest.status = QuestStatus.DONE
        quest.completed_at = time.time()
        quest.persist()

        pack_md = build_discovery_pack(quest)
        (qdir / "discovery_pack.md").write_text(pack_md, encoding="utf-8")

        event_logger.emit(
            "quest.complete",
            {
                "quest_id": quest_id,
                "best": quest.root.best_leaf().state.summary() if quest.root else None,
            },
        )
    except Exception as exc:  # noqa: BLE001
        log.exception("quest failed")
        quest.status = QuestStatus.ERROR
        quest.error = str(exc)
        quest.completed_at = time.time()
        quest.persist()
    return quest


def run_quest_async(
    topic: str,
    cfg: MCTSConfig | None = None,
    quest_id: str | None = None,
) -> tuple[Quest, threading.Thread]:
    cfg = cfg or MCTSConfig()
    quest_id = quest_id or _new_quest_id(topic)
    qdir = quest_dir(quest_id)
    events_path = qdir / "events.ndjson"
    quest = Quest(quest_id=quest_id, topic=topic, cfg=cfg, events_path=events_path)
    quest.persist()

    def worker() -> None:
        run_quest(topic, cfg=cfg, quest_id=quest_id)

    thread = threading.Thread(target=worker, daemon=True, name=f"quest-{quest_id}")
    thread.start()
    return quest, thread
