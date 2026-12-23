"""Offline multi-turn replay tests for the white-box Agent Loop."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from my_agent.harness.guard import BudgetExceededError
from my_agent.llm.mock import ReplayLLMProvider
from my_agent.loop import run_agent_loop
from my_agent.tools.base import ToolExecutor
from my_agent.tools.filesystem import make_filesystem_tools
from my_agent.tools.web_search import make_web_search_tool
from my_agent.types import BudgetLimits, Message, ModelReply, ToolCall


def test_three_turn_loop_feedback_and_trace_persistence(tmp_path: Path) -> None:
    workspace = tmp_path / "ws"
    workspace.mkdir()
    (workspace / "brief.md").write_text("17:00 前返回龙翔桥取行李。", encoding="utf-8")
    runs_dir = tmp_path / "runs"

    executor = ToolExecutor(
        [
            *make_filesystem_tools(workspace),
            make_web_search_tool(
                backend=lambda q, n: [
                    {"title": f"结果:{q}", "url": "https://example.org", "snippet": "开放至 16:30"}
                ][:n]
            ),
        ]
    )

    provider = ReplayLLMProvider(
        [
            ModelReply(
                content="",
                finish_reason="tool_calls",
                tool_calls=(
                    ToolCall("call_read", "read_file", '{"path": "brief.md"}'),
                ),
            ),
            ModelReply(
                content="",
                finish_reason="tool_calls",
                tool_calls=(
                    ToolCall("call_search", "web_search", '{"query": "龙翔桥 地铁", "max_results": 1}'),
                ),
            ),
            ModelReply(
                content="已确认 17:00 前返程取行李，并完成检索。",
                finish_reason="stop",
            ),
        ]
    )

    result = run_agent_loop(
        task="读 brief.md 并补查交通信息。",
        provider=provider,
        executor=executor,
        runs_dir=runs_dir,
    )

    assert "17:00" in result.answer
    assert result.budget == {"model_calls": 3, "tool_calls": 2, "search_calls": 1}

    # Verify round-by-round context growth seen by the model
    assert [len(req) for req in provider.recorded_requests] == [2, 4, 6]
    # Round 2 must actually see the file contents from round 1 via matching call_id
    round2_tool_msg = provider.recorded_requests[1][-1]
    assert round2_tool_msg.role == "tool"
    assert round2_tool_msg.tool_call_id == "call_read"
    assert "17:00 前返回龙翔桥取行李" in round2_tool_msg.content

    # Verify black-box artifacts on disk
    assert result.run_dir is not None
    run_path = Path(result.run_dir)
    saved_messages = json.loads((run_path / "messages.json").read_text(encoding="utf-8"))
    saved_meta = json.loads((run_path / "trace_meta.json").read_text(encoding="utf-8"))
    assert len(saved_messages) == 7
    assert saved_meta["status"] == "completed"
    assert (run_path / "answer.md").read_text(encoding="utf-8").strip() == result.answer


def test_finally_persists_trace_even_when_model_budget_trips(tmp_path: Path) -> None:
    workspace = tmp_path / "ws"
    workspace.mkdir()
    runs_dir = tmp_path / "runs"

    executor = ToolExecutor(make_filesystem_tools(workspace))
    provider = ReplayLLMProvider(
        [
            ModelReply(
                content="",
                finish_reason="tool_calls",
                tool_calls=(ToolCall("c1", "list_files", "{}"),),
            ),
        ]
    )

    with pytest.raises(BudgetExceededError, match="模型调用硬上限"):
        run_agent_loop(
            task="不断循环测试熔断",
            provider=provider,
            executor=executor,
            budget_limits=BudgetLimits(max_model_calls=1, max_tool_calls=8, max_search_calls=4),
            runs_dir=runs_dir,
        )

    run_dirs = list(runs_dir.iterdir())
    assert len(run_dirs) == 1
    meta = json.loads((run_dirs[0] / "trace_meta.json").read_text(encoding="utf-8"))
    messages = json.loads((run_dirs[0] / "messages.json").read_text(encoding="utf-8"))
    assert meta["status"] == "failed"
    assert "BudgetExceededError" in meta["error"]
    assert len(messages) == 4  # system + user + assistant tool_call + tool output
    assert not (run_dirs[0] / "answer.md").exists()


def test_projection_hook_decouples_ledger_from_model_view(tmp_path: Path) -> None:
    """Proves the v0.3 projection seam already works without touching loop.py."""
    workspace = tmp_path / "ws"
    workspace.mkdir()
    executor = ToolExecutor(make_filesystem_tools(workspace))
    provider = ReplayLLMProvider([ModelReply(content="ok", finish_reason="stop")])

    def drop_nothing_but_tag(ledger: tuple[Message, ...] | list[Message]) -> list[Message]:
        return [
            *ledger,
            Message(role="system", content="[projected-view-tag]"),
        ]

    result = run_agent_loop(
        task="test seam",
        provider=provider,
        executor=executor,
        project_messages=drop_nothing_but_tag,
    )
    # Model received the projected tag, while the canonical ledger stayed clean
    assert provider.recorded_requests[0][-1].content == "[projected-view-tag]"
    assert all(m.content != "[projected-view-tag]" for m in result.ledger)
