"""FastAPI server — REST + SSE for the Next.js frontend.

Endpoints:
  POST /api/quests                   create a quest (returns quest_id)
  GET  /api/quests                   list all quests on disk
  GET  /api/quests/{quest_id}        fetch snapshot
  POST /api/quests/{quest_id}/run    start MCTS in background (no-op if already running)
  GET  /api/quests/{quest_id}/events SSE stream of MCTS events
  GET  /api/quests/{quest_id}/pack   return discovery_pack.md
"""

from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, Field
from sse_starlette.sse import EventSourceResponse

from prism.mcts.tree import MCTSConfig
from prism.pipeline.runner import Quest, QuestStatus, run_quest_async
from prism.utils.io import load_quest, quest_dir, results_root
from prism.utils.logger import get_logger

load_dotenv()
log = get_logger()

app = FastAPI(title="PRISM", version="0.1.0")

_CORS = os.environ.get("PRISM_CORS_ORIGIN", "http://localhost:3000")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[_CORS, "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_QUESTS: dict[str, Quest] = {}


# ---------- schemas ----------


class CreateQuestRequest(BaseModel):
    topic: str = Field(..., min_length=4, max_length=512)
    n_rollouts: int = Field(4, ge=1, le=24)
    max_depth: int = Field(3, ge=1, le=6)
    c_uct: float = Field(1.414, ge=0.0, le=5.0)
    auto_run: bool = Field(True, description="Start rollouts immediately.")


class CreateQuestResponse(BaseModel):
    quest_id: str
    status: str


# ---------- helpers ----------


def _disk_quests() -> list[dict]:
    items: list[dict] = []
    for qdir in sorted(results_root().iterdir()):
        if not qdir.is_dir():
            continue
        data = load_quest(qdir.name)
        if data:
            items.append({
                "quest_id": data.get("quest_id"),
                "topic": data.get("topic"),
                "status": data.get("status"),
                "created_at": data.get("created_at"),
                "completed_at": data.get("completed_at"),
            })
    return items


# ---------- routes ----------


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "version": app.version}


@app.post("/api/quests", response_model=CreateQuestResponse)
def create_quest(req: CreateQuestRequest) -> CreateQuestResponse:
    cfg = MCTSConfig(
        n_rollouts=req.n_rollouts,
        max_depth=req.max_depth,
        c_uct=req.c_uct,
    )
    quest, _ = run_quest_async(req.topic, cfg=cfg) if req.auto_run else run_quest_async(
        req.topic, cfg=cfg
    )
    _QUESTS[quest.quest_id] = quest
    return CreateQuestResponse(quest_id=quest.quest_id, status=quest.status.value)


@app.get("/api/quests")
def list_quests() -> dict:
    return {"quests": _disk_quests()}


@app.get("/api/quests/{quest_id}")
def get_quest(quest_id: str) -> dict:
    quest = _QUESTS.get(quest_id)
    if quest is not None:
        return quest.summary()
    data = load_quest(quest_id)
    if not data:
        raise HTTPException(404, f"quest {quest_id} not found")
    return data


@app.post("/api/quests/{quest_id}/run")
def rerun_quest(quest_id: str) -> dict:
    existing = _QUESTS.get(quest_id)
    if existing is not None and existing.status == QuestStatus.RUNNING:
        return {"quest_id": quest_id, "status": "already_running"}
    data = load_quest(quest_id)
    if not data:
        raise HTTPException(404, f"quest {quest_id} not found")
    topic = data.get("topic") or ""
    cfg = MCTSConfig(
        n_rollouts=data.get("config", {}).get("n_rollouts", 4),
        max_depth=data.get("config", {}).get("max_depth", 3),
        c_uct=data.get("config", {}).get("c_uct", 1.414),
    )
    quest, _ = run_quest_async(topic, cfg=cfg, quest_id=quest_id)
    _QUESTS[quest_id] = quest
    return {"quest_id": quest_id, "status": quest.status.value}


@app.get("/api/quests/{quest_id}/events")
async def quest_events(quest_id: str):
    qdir = quest_dir(quest_id)
    events_path = qdir / "events.ndjson"
    if not events_path.exists():
        events_path.touch()

    async def event_generator():
        offset = 0
        while True:
            if await _request_disconnected():
                break
            try:
                size = events_path.stat().st_size
            except FileNotFoundError:
                await asyncio.sleep(0.5)
                continue

            if size > offset:
                with events_path.open("r", encoding="utf-8") as fh:
                    fh.seek(offset)
                    chunk = fh.read()
                    offset = fh.tell()
                for line in chunk.splitlines():
                    if not line.strip():
                        continue
                    try:
                        payload = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    yield {
                        "event": payload.get("kind", "message"),
                        "data": json.dumps(payload),
                    }
                    if payload.get("kind") == "quest.complete":
                        return

            data = load_quest(quest_id) or {}
            if data.get("status") in ("done", "error"):
                yield {"event": "quest.final", "data": json.dumps(data)}
                return
            await asyncio.sleep(0.5)

    return EventSourceResponse(event_generator())


async def _request_disconnected() -> bool:
    # sse_starlette handles client disconnect automatically; placeholder for
    # forward compatibility.
    return False


@app.get("/api/quests/{quest_id}/pack", response_class=PlainTextResponse)
def discovery_pack(quest_id: str) -> str:
    path: Path = quest_dir(quest_id) / "discovery_pack.md"
    if not path.exists():
        raise HTTPException(404, "discovery pack not yet generated")
    return path.read_text(encoding="utf-8")
