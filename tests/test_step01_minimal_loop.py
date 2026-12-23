"""Step 01 单文件最小循环（steps/step01_minimal_loop.py）自动化测试。"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest


def _load_step01_module():
    script_path = Path(__file__).resolve().parent.parent / "steps" / "step01_minimal_loop.py"
    spec = importlib.util.spec_from_file_location("step01_minimal_loop", script_path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_step01_minimal_loop_completes_and_writes_blackbox(tmp_path: Path) -> None:
    step01 = _load_step01_module()
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    (workspace / "sample_note.md").write_text(
        "# 测试笔记\n- 原则：决策交给模型，安全边界由程序死守。\n",
        encoding="utf-8",
    )
    runs_dir = tmp_path / "runs"

    result = step01.run_agent_loop(
        task="检查工作区并写入摘要",
        call_model=step01.make_offline_replay_model(),
        workspace=workspace,
        runs_dir=runs_dir,
        verbose=False,
    )

    assert result["steps"] == 4
    assert result["tool_calls_count"] == 3
    assert result["message_count"] == 9  # system + user + 3*(assistant+tool) + final assistant
    assert (workspace / "step01_summary.md").is_file()

    run_dir = Path(result["run_dir"])
    meta = json.loads((run_dir / "trace_meta.json").read_text(encoding="utf-8"))
    saved_messages = json.loads((run_dir / "messages.json").read_text(encoding="utf-8"))
    assert meta["status"] == "completed"
    assert meta["model_steps"] == 4
    assert len(saved_messages) == 9
    assert (run_dir / "answer.md").is_file()


def test_step01_blocks_path_escape_outside_workspace(tmp_path: Path) -> None:
    step01 = _load_step01_module()
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    outside = tmp_path / "secret.txt"
    outside.write_text("top-secret", encoding="utf-8")

    raw = step01.execute_tool("read_file", '{"path": "../secret.txt"}', workspace)
    payload = json.loads(raw)
    assert payload["ok"] is False
    assert "拒绝访问" in payload["error"]


def test_step01_trips_max_steps_and_still_persists_trace(tmp_path: Path) -> None:
    step01 = _load_step01_module()
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    runs_dir = tmp_path / "runs"

    def always_call_tool(messages, tools):
        return {
            "role": "assistant",
            "content": "",
            "tool_calls": [
                {
                    "id": "call_loop",
                    "type": "function",
                    "function": {"name": "list_files", "arguments": "{}"},
                }
            ],
        }

    with pytest.raises(RuntimeError, match="最大循环步数上限"):
        step01.run_agent_loop(
            task="死循环熔断测试",
            call_model=always_call_tool,
            workspace=workspace,
            runs_dir=runs_dir,
            max_steps=2,
            verbose=False,
        )

    run_dirs = list(runs_dir.iterdir())
    assert len(run_dirs) == 1
    meta = json.loads((run_dirs[0] / "trace_meta.json").read_text(encoding="utf-8"))
    assert meta["status"] == "max_steps_reached"
    assert meta["model_steps"] == 2
