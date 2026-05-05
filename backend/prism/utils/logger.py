"""Structured JSON logger + per-quest NDJSON event stream.

The EventLogger is the bridge to the SSE endpoint: every MCTS step writes one
NDJSON line that the FastAPI server tails and forwards to clients.
"""

from __future__ import annotations

import json
import sys
import threading
import time
from collections import defaultdict
from pathlib import Path
from typing import Any

from loguru import logger as _loguru

_CONFIGURED = False


def get_logger():
    global _CONFIGURED
    if not _CONFIGURED:
        _loguru.remove()
        _loguru.add(
            sys.stderr,
            format="<green>{time:HH:mm:ss}</green> | <level>{level:<7}</level> | <cyan>{name}</cyan> | {message}",
            level="INFO",
        )
        _CONFIGURED = True
    return _loguru


class EventLogger:
    """Per-quest append-only event log.

    Events are JSON objects with at least {ts, step, kind}. Consumers (SSE)
    watch the file and stream new lines as they arrive.
    """

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._subscribers: list[Any] = []
        # Touch the file so tailers can open it immediately.
        self.path.touch(exist_ok=True)

    def emit(self, kind: str, payload: dict | None = None, step: int | None = None) -> dict:
        evt = {
            "ts": time.time(),
            "kind": kind,
            "step": step,
            **(payload or {}),
        }
        line = json.dumps(evt, default=str)
        with self._lock:
            with self.path.open("a", encoding="utf-8") as fh:
                fh.write(line + "\n")
            subs = list(self._subscribers)
        for queue in subs:
            try:
                queue.put_nowait(evt)
            except Exception:
                pass
        return evt

    def subscribe(self, queue: Any) -> None:
        with self._lock:
            self._subscribers.append(queue)

    def unsubscribe(self, queue: Any) -> None:
        with self._lock:
            if queue in self._subscribers:
                self._subscribers.remove(queue)


class CostTracker:
    """Tiny per-process token/$ tracker."""

    PRICING = {
        # $/1M tokens (input, output). Rough March 2026 reference pricing.
        "gpt-4o": (2.50, 10.00),
        "gpt-4o-mini": (0.15, 0.60),
    }

    def __init__(self) -> None:
        self._totals: dict[str, dict[str, int | float]] = defaultdict(
            lambda: {"in": 0, "out": 0, "calls": 0, "usd": 0.0}
        )

    def record(self, model: str, prompt_tokens: int, completion_tokens: int) -> None:
        key = model.split("/")[-1]
        rec = self._totals[key]
        rec["in"] += prompt_tokens
        rec["out"] += completion_tokens
        rec["calls"] += 1
        p_in, p_out = self.PRICING.get(key, (0.0, 0.0))
        rec["usd"] += (prompt_tokens * p_in + completion_tokens * p_out) / 1_000_000

    def snapshot(self) -> dict:
        return {k: dict(v) for k, v in self._totals.items()}
