"""Provider-neutral LLM interface and stable failure codes.

DSH counterpart: `@deepseek-ai/dsh-llm` — consumers route on stable error codes
(`MISSING_CREDENTIAL`, `HTTP_401`, `TRUNCATED_OUTPUT`, etc.) instead of parsing
raw provider exception strings.
"""

from __future__ import annotations

from typing import Protocol, Sequence

from my_agent.types import Message, ModelReply, ToolSpec


class LlmError(RuntimeError):
    """Normalized LLM failure with a stable machine-readable code."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(f"[{code}] {message}")
        self.code = code
        self.detail = message


class LLMProvider(Protocol):
    """Minimal synchronous chat-completion contract for v0.1."""

    def complete(
        self,
        messages: Sequence[Message],
        tools: Sequence[ToolSpec],
    ) -> ModelReply:
        """Invoke the model once and return a normalized ModelReply."""
        ...
