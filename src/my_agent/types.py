"""Provider-neutral domain types for the Agent kernel.

DSH counterpart: `@deepseek-ai/dsh-llm/src/types.ts` — keep the loop and ledger
speaking one stable internal vocabulary while each adapter owns wire formats.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

Role = Literal["system", "user", "assistant", "tool"]
FinishReason = Literal["stop", "tool_calls", "length", "content_filter", "unknown"]


@dataclass(frozen=True, slots=True)
class ToolSpec:
    """Declarative schema exposed to the LLM plus strict local allowlist metadata."""

    name: str
    description: str
    parameters: dict[str, Any]
    required_keys: frozenset[str] = field(default_factory=frozenset)
    optional_keys: frozenset[str] = field(default_factory=frozenset)
    is_search: bool = False

    @property
    def allowed_keys(self) -> frozenset[str]:
        return self.required_keys | self.optional_keys

    def to_openai_tool(self) -> dict[str, Any]:
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }


@dataclass(frozen=True, slots=True)
class ToolCall:
    """A single structured tool invocation proposed by the model."""

    call_id: str
    name: str
    raw_arguments: str


@dataclass(frozen=True, slots=True)
class ModelReply:
    """Normalized model output returned by any LLMProvider adapter."""

    content: str
    tool_calls: tuple[ToolCall, ...] = ()
    finish_reason: FinishReason = "stop"
    usage: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class Message:
    """Canonical ledger entry stored across turns and projected into LLM requests."""

    role: Role
    content: str
    tool_calls: tuple[ToolCall, ...] = ()
    tool_call_id: str | None = None
    name: str | None = None

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {"role": self.role, "content": self.content}
        if self.tool_calls:
            payload["tool_calls"] = [
                {
                    "id": tc.call_id,
                    "type": "function",
                    "function": {"name": tc.name, "arguments": tc.raw_arguments},
                }
                for tc in self.tool_calls
            ]
        if self.tool_call_id is not None:
            payload["tool_call_id"] = self.tool_call_id
        if self.name is not None:
            payload["name"] = self.name
        return payload


@dataclass(frozen=True, slots=True)
class BudgetLimits:
    """Three-tier watchdog limits from How-Agentic Ch.1."""

    max_model_calls: int = 6
    max_tool_calls: int = 8
    max_search_calls: int = 4


@dataclass(slots=True)
class BudgetState:
    """Mutable runtime counters owned strictly by the Harness."""

    model_calls: int = 0
    tool_calls: int = 0
    search_calls: int = 0

    def to_dict(self) -> dict[str, int]:
        return {
            "model_calls": self.model_calls,
            "tool_calls": self.tool_calls,
            "search_calls": self.search_calls,
        }


@dataclass(frozen=True, slots=True)
class RunResult:
    """Final structured outcome of one Agent Loop execution."""

    answer: str
    ledger: tuple[Message, ...]
    budget: dict[str, int]
    run_dir: str | None = None
