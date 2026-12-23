"""Black-box flight recorder for post-mortem inspection and offline replay."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence

from my_agent.types import Message


def save_run_trace(
    *,
    runs_dir: Path,
    messages: Sequence[Message],
    budget: dict[str, int],
    status: str,
    answer: str | None = None,
    error: str | None = None,
    run_id: str | None = None,
) -> Path:
    """Persist full ledger (`messages.json`), metadata, and optional `answer.md`."""
    stamp = run_id or datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-%f")
    run_dir = runs_dir / stamp
    run_dir.mkdir(parents=True, exist_ok=True)

    messages_payload = [msg.to_dict() for msg in messages]
    (run_dir / "messages.json").write_text(
        json.dumps(messages_payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    meta: dict[str, Any] = {
        "run_id": stamp,
        "status": status,
        "message_count": len(messages),
        "budget": budget,
        "error": error,
    }
    (run_dir / "trace_meta.json").write_text(
        json.dumps(meta, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    if answer is not None:
        (run_dir / "answer.md").write_text(answer + "\n", encoding="utf-8")

    return run_dir
