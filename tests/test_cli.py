"""CLI tests ensuring learning demos and live runs share the single my_agent kernel."""

from __future__ import annotations

import json
from pathlib import Path

from my_agent.cli import main


def test_cli_offline_demo_writes_unified_budget_trace(tmp_path: Path, capsys) -> None:
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    (workspace / "sample_note.md").write_text("# 示例\n- 原则：护栏由程序死守。\n", encoding="utf-8")
    runs_dir = tmp_path / "runs"

    code = main(["--offline-demo", "--workspace", str(workspace), "--runs-dir", str(runs_dir)])
    assert code == 0

    out = capsys.readouterr().out
    assert "预算统计" in out
    assert "model_calls" in out

    run_dirs = list(runs_dir.iterdir())
    assert len(run_dirs) == 1
    meta = json.loads((run_dirs[0] / "trace_meta.json").read_text(encoding="utf-8"))
    assert meta["status"] == "completed"
    assert meta["budget"] == {"model_calls": 3, "tool_calls": 3, "search_calls": 1}
    assert (run_dirs[0] / "answer.md").is_file()


def test_cli_compare_mode_runs_same_kernel_and_records_budget(tmp_path: Path, capsys) -> None:
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    (workspace / "sample_note.md").write_text("# 示例\n- 原则：核心循环负责闭环。\n", encoding="utf-8")
    runs_dir = tmp_path / "runs"

    code = main(["--compare", "--workspace", str(workspace), "--runs-dir", str(runs_dir)])
    assert code == 0

    out = capsys.readouterr().out
    assert "对照 A" in out
    assert "对照 B" in out
    assert "src/my_agent/loop.py" in out

    run_dirs = list(runs_dir.iterdir())
    assert len(run_dirs) == 1
    meta = json.loads((run_dirs[0] / "trace_meta.json").read_text(encoding="utf-8"))
    assert meta["status"] == "completed"
    assert meta["budget"]["model_calls"] == 3
    assert meta["budget"]["tool_calls"] == 3
    assert meta["budget"]["search_calls"] == 1
