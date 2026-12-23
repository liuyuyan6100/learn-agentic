"""Deterministic offline replay provider for unit tests and zero-cost demos."""

from __future__ import annotations

from typing import Sequence

from my_agent.llm.base import LlmError
from my_agent.types import Message, ModelReply, ToolSpec


class ReplayLLMProvider:
    """Yields scripted ModelReply items while recording every exact input snapshot."""

    def __init__(self, replies: Sequence[ModelReply]) -> None:
        self._replies = list(replies)
        self.recorded_requests: list[tuple[Message, ...]] = []

    def complete(
        self,
        messages: Sequence[Message],
        tools: Sequence[ToolSpec],
    ) -> ModelReply:
        self.recorded_requests.append(tuple(messages))
        if not self._replies:
            raise LlmError("REPLAY_EXHAUSTED", "No more scripted replies left in ReplayLLMProvider.")
        return self._replies.pop(0)
