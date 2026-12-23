"""Core Harness guardrails (How-Agentic Ch.1).

Maps directly to classic systems/embedded defensive engineering:
- Path sandbox (`resolve_safe_path`): memory/address boundary check
- Strict argument allowlist (`validate_arguments`): input frame validation
- Three-tier budget watchdog (`BudgetGuard`): soft degradation vs hard trip
- Error sanitization (`sanitize_error`): bus fault isolation without secret leaks
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

from my_agent.types import BudgetLimits, BudgetState, ToolSpec

_SECRET_PATTERNS = (
    re.compile(r"Bearer\s+[A-Za-z0-9._\-]+", re.IGNORECASE),
    re.compile(r"sk-[A-Za-z0-9_\-]{8,}"),
    re.compile(r"tvly-[A-Za-z0-9_\-]{8,}"),
)


class GuardrailError(ValueError):
    """Recoverable guardrail violation returned to the model as structured feedback."""


class BudgetExceededError(RuntimeError):
    """Hard watchdog trip that aborts the Agent Loop immediately."""


def resolve_safe_path(base_dir: Path, raw_path: str) -> Path:
    """Resolve `raw_path` strictly inside `base_dir`, blocking traversal & symlinks."""
    if not isinstance(raw_path, str) or not raw_path.strip():
        raise GuardrailError("路径不能为空。")

    candidate = Path(raw_path.strip())
    if candidate.is_absolute() or candidate.drive:
        raise GuardrailError(f"禁止使用绝对路径或盘符路径：{raw_path}")

    resolved_base = base_dir.resolve()
    resolved_target = (resolved_base / candidate).resolve()
    if not resolved_target.is_relative_to(resolved_base):
        raise GuardrailError(f"路径越界，已拦截：{raw_path}")
    return resolved_target


def validate_arguments(spec: ToolSpec, raw_arguments: str) -> dict[str, Any]:
    """Parse JSON arguments and enforce exact key allowlist & required fields."""
    try:
        parsed = json.loads(raw_arguments or "{}")
    except json.JSONDecodeError as exc:
        raise GuardrailError(f"工具参数不是合法 JSON（{exc.msg}）。") from None

    if not isinstance(parsed, dict):
        raise GuardrailError("工具参数必须是 JSON 对象。")

    keys = set(parsed.keys())
    unknown = sorted(keys - set(spec.allowed_keys))
    if unknown:
        raise GuardrailError(f"包含未声明的多余参数：{', '.join(unknown)}")

    missing = sorted(set(spec.required_keys) - keys)
    if missing:
        raise GuardrailError(f"缺少必填参数：{', '.join(missing)}")

    return parsed


def sanitize_error(exc: Exception) -> str:
    """Redact potential credentials or verbose low-level internals before feeding back."""
    text = f"{type(exc).__name__}: {exc}"
    for pattern in _SECRET_PATTERNS:
        text = pattern.sub("[REDACTED]", text)
    if len(text) > 240:
        text = text[:237] + "..."
    return text


class BudgetGuard:
    """Three-tier watchdog separating hard stop from soft degradation.

    - `max_model_calls`: hard stop (prevents runaway reasoning loop)
    - `max_tool_calls`: hard stop (caps total external actions)
    - `max_search_calls`: soft degrade (returns explicit feedback so the model can
      finish using already-collected evidence and state remaining gaps)
    """

    def __init__(self, limits: BudgetLimits, state: BudgetState | None = None) -> None:
        self.limits = limits
        self.state = state or BudgetState()

    def consume_model_call(self) -> None:
        if self.state.model_calls >= self.limits.max_model_calls:
            raise BudgetExceededError(
                f"已达到模型调用硬上限（{self.limits.max_model_calls} 轮），循环熔断。"
            )
        self.state.model_calls += 1

    def check_tool_call(self, spec: ToolSpec) -> str | None:
        """Consume tool budget. Returns a soft-degrade error message or None if allowed."""
        if self.state.tool_calls >= self.limits.max_tool_calls:
            raise BudgetExceededError(
                f"已达到工具调用总上限（{self.limits.max_tool_calls} 次），循环熔断。"
            )
        self.state.tool_calls += 1

        if spec.is_search:
            if self.state.search_calls >= self.limits.max_search_calls:
                return (
                    f"搜索次数已用尽（上限 {self.limits.max_search_calls} 次），"
                    "请不要再发起搜索，改用已有资料完成回答并明确说明未核实缺项。"
                )
            self.state.search_calls += 1
        return None
