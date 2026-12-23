"""Unit tests verifying all 5 How-Agentic Ch.1 Harness guardrails."""

from __future__ import annotations

import json
import urllib.request
from pathlib import Path

import pytest

from my_agent.harness.guard import (
    BudgetExceededError,
    BudgetGuard,
    GuardrailError,
    resolve_safe_path,
    sanitize_error,
    validate_arguments,
)
from my_agent.llm.base import LlmError
from my_agent.llm.openai_compat import NoRedirectHandler, OpenAICompatProvider
from my_agent.tools.base import RegisteredTool, ToolExecutor
from my_agent.tools.filesystem import make_filesystem_tools
from my_agent.tools.web_search import make_web_search_tool
from my_agent.types import BudgetLimits, ToolCall, ToolSpec


def test_path_sandbox_blocks_traversal_absolute_and_symlink(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    workspace.mkdir()
    outside = tmp_path / "secret.txt"
    outside.write_text("top-secret", encoding="utf-8")

    # Normal relative path passes
    assert resolve_safe_path(workspace, "sub/a.md") == (workspace / "sub" / "a.md").resolve()

    # Relative traversal blocked
    with pytest.raises(GuardrailError, match="路径越界"):
        resolve_safe_path(workspace, "../secret.txt")

    # Absolute path blocked
    with pytest.raises(GuardrailError, match="禁止使用绝对路径"):
        resolve_safe_path(workspace, str(outside))

    # Symlink escaping sandbox blocked
    escape_link = workspace / "link.txt"
    escape_link.symlink_to(outside)
    with pytest.raises(GuardrailError, match="路径越界"):
        resolve_safe_path(workspace, "link.txt")


def test_argument_allowlist_blocks_extra_and_missing_keys() -> None:
    spec = ToolSpec(
        name="read_file",
        description="read",
        parameters={},
        required_keys=frozenset({"path"}),
    )

    assert validate_arguments(spec, '{"path": "a.md"}') == {"path": "a.md"}

    with pytest.raises(GuardrailError, match="多余参数"):
        validate_arguments(spec, '{"path": "a.md", "sudo": true}')

    with pytest.raises(GuardrailError, match="缺少必填参数"):
        validate_arguments(spec, "{}")

    with pytest.raises(GuardrailError, match="合法 JSON"):
        validate_arguments(spec, "{broken")


def test_three_tier_budget_soft_degrade_vs_hard_stop() -> None:
    search_calls = 0

    def fake_search(query: str, max_results: int) -> list[dict[str, str]]:
        nonlocal search_calls
        search_calls += 1
        return [{"title": query, "url": "https://example.com", "snippet": "ok"}]

    executor = ToolExecutor([make_web_search_tool(backend=fake_search)])
    budget = BudgetGuard(BudgetLimits(max_model_calls=6, max_tool_calls=3, max_search_calls=1))

    # 1st search succeeds
    res1 = json.loads(
        executor.execute(ToolCall("c1", "web_search", '{"query": "q1"}'), budget)
    )
    assert res1["ok"] is True
    assert search_calls == 1

    # 2nd search triggers SOFT degradation (does not raise, does not hit search backend)
    res2 = json.loads(
        executor.execute(ToolCall("c2", "web_search", '{"query": "q2"}'), budget)
    )
    assert res2["ok"] is False
    assert "搜索次数已用尽" in res2["error"]
    assert search_calls == 1
    assert budget.state.tool_calls == 2
    assert budget.state.search_calls == 1

    # 3rd tool call still allowed within max_tool_calls=3 (soft-degraded again)
    res3 = json.loads(
        executor.execute(ToolCall("c3", "web_search", '{"query": "q3"}'), budget)
    )
    assert res3["ok"] is False
    assert budget.state.tool_calls == 3

    # 4th tool call hits HARD tool cap
    with pytest.raises(BudgetExceededError, match="工具调用总上限"):
        executor.execute(ToolCall("c4", "web_search", '{"query": "q4"}'), budget)


def test_error_sanitization_redacts_secrets() -> None:
    def leaky_handler(_: dict) -> dict:
        raise RuntimeError("Upstream failed with Authorization: Bearer sk-secret1234567890")

    spec = ToolSpec(name="leaky", description="leaky", parameters={})
    executor = ToolExecutor([RegisteredTool(spec=spec, handler=leaky_handler)])
    budget = BudgetGuard(BudgetLimits())

    raw = executor.execute(ToolCall("c1", "leaky", "{}"), budget)
    parsed = json.loads(raw)
    assert parsed["ok"] is False
    assert "sk-secret1234567890" not in parsed["error"]
    assert "[REDACTED]" in parsed["error"]
    assert "[REDACTED]" in sanitize_error(RuntimeError("tvly-abcdefghijklmn"))


def test_no_redirect_and_finish_reason_guardrails() -> None:
    handler = NoRedirectHandler()
    req = urllib.request.Request("https://api.example.com/v1/chat/completions")
    with pytest.raises(LlmError) as exc_info:
        handler.redirect_request(req, None, 302, "Found", {}, "https://evil.example.com")
    assert exc_info.value.code == "REDIRECT_BLOCKED"

    # Truncated finish_reason='length' must be rejected
    with pytest.raises(LlmError) as finish_exc:
        OpenAICompatProvider.parse_response(
            {
                "choices": [
                    {
                        "finish_reason": "length",
                        "message": {"role": "assistant", "content": "halfway..."},
                    }
                ]
            }
        )
    assert finish_exc.value.code == "UNEXPECTED_FINISH_REASON"


def test_write_file_protects_existing_files_by_default(tmp_path: Path) -> None:
    executor = ToolExecutor(make_filesystem_tools(tmp_path))
    budget = BudgetGuard(BudgetLimits())

    # First write succeeds
    res1 = json.loads(
        executor.execute(
            ToolCall("c1", "write_file", '{"path": "out.md", "content": "v1"}'),
            budget,
        )
    )
    assert res1["ok"] is True
    assert (tmp_path / "out.md").read_text(encoding="utf-8") == "v1"

    # Second write without overwrite=true is rejected
    res2 = json.loads(
        executor.execute(
            ToolCall("c2", "write_file", '{"path": "out.md", "content": "v2"}'),
            budget,
        )
    )
    assert res2["ok"] is False
    assert "禁止覆盖" in res2["error"]
    assert (tmp_path / "out.md").read_text(encoding="utf-8") == "v1"
