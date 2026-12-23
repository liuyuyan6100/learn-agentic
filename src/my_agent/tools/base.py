"""Minimal guarded tool executor (v0.1 foundation for v0.2 ToolRegistry).

DSH counterpart: `@deepseek-ai/dsh-tools` — the loop never invokes raw handlers
directly; every tool call passes through one guarded dispatch boundary.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any, Callable, Iterable

from my_agent.harness.guard import (
    BudgetExceededError,
    BudgetGuard,
    GuardrailError,
    sanitize_error,
    validate_arguments,
)
from my_agent.types import ToolCall, ToolSpec

ToolHandler = Callable[[dict[str, Any]], dict[str, Any]]


@dataclass(frozen=True, slots=True)
class RegisteredTool:
    spec: ToolSpec
    handler: ToolHandler


class ToolExecutor:
    """Validates, meters, executes, and safely serializes tool invocations."""

    def __init__(self, tools: Iterable[RegisteredTool]) -> None:
        self._tools: dict[str, RegisteredTool] = {}
        for tool in tools:
            if tool.spec.name in self._tools:
                raise ValueError(f"Duplicate tool registration: {tool.spec.name}")
            self._tools[tool.spec.name] = tool

    @property
    def specs(self) -> tuple[ToolSpec, ...]:
        return tuple(tool.spec for tool in self._tools.values())

    def execute(self, call: ToolCall, budget: BudgetGuard) -> str:
        """Run one tool call under full Harness guardrails and return JSON string."""
        tool = self._tools.get(call.name)
        if tool is None:
            return _json_result(ok=False, error=f"未知工具：{call.name}")

        soft_limit_msg = budget.check_tool_call(tool.spec)
        if soft_limit_msg is not None:
            return _json_result(ok=False, error=soft_limit_msg)

        try:
            args = validate_arguments(tool.spec, call.raw_arguments)
            data = tool.handler(args)
            return _json_result(ok=True, data=data)
        except BudgetExceededError:
            raise
        except GuardrailError as exc:
            return _json_result(ok=False, error=str(exc))
        except Exception as exc:
            return _json_result(ok=False, error=f"工具执行失败（已脱敏）：{sanitize_error(exc)}")


def _json_result(*, ok: bool, data: Any = None, error: str | None = None) -> str:
    payload: dict[str, Any] = {"ok": ok}
    if data is not None:
        payload["data"] = data
    if error is not None:
        payload["error"] = error
    return json.dumps(payload, ensure_ascii=False)
