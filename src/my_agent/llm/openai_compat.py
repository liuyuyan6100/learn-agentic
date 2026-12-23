"""Stdlib-only OpenAI-compatible Chat Completions adapter.

Includes two How-Agentic Ch.1 channel guardrails:
1. NoRedirectHandler: refuses HTTP 3xx redirects so `Authorization: Bearer ...`
   can never leak to an unintended third-party host.
2. Strict finish_reason check: only accepts `stop` or `tool_calls` so truncated
   outputs (`length`) cannot silently slip into the loop.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any, Sequence

from my_agent.llm.base import LlmError
from my_agent.types import FinishReason, Message, ModelReply, ToolCall, ToolSpec


class NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Block all HTTP 3xx redirects to prevent Authorization header leakage."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[override]
        raise LlmError(
            "REDIRECT_BLOCKED",
            f"Refused HTTP {code} redirect to protect API credentials.",
        )


def build_no_redirect_opener() -> urllib.request.OpenerDirector:
    return urllib.request.build_opener(NoRedirectHandler())


class OpenAICompatProvider:
    """Calls `/chat/completions` on any OpenAI-compatible endpoint."""

    def __init__(
        self,
        *,
        api_base: str,
        api_key: str,
        model: str,
        timeout_sec: int = 60,
        opener: urllib.request.OpenerDirector | None = None,
    ) -> None:
        self.api_base = api_base.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.timeout_sec = timeout_sec
        self._opener = opener or build_no_redirect_opener()

    def build_payload(
        self,
        messages: Sequence[Message],
        tools: Sequence[ToolSpec],
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": [msg.to_dict() for msg in messages],
        }
        if tools:
            payload["tools"] = [tool.to_openai_tool() for tool in tools]
            payload["tool_choice"] = "auto"
        return payload

    def complete(
        self,
        messages: Sequence[Message],
        tools: Sequence[ToolSpec],
    ) -> ModelReply:
        if not self.api_key:
            raise LlmError("MISSING_CREDENTIAL", "AGENT_API_KEY is not configured.")

        url = f"{self.api_base}/chat/completions"
        body = json.dumps(self.build_payload(messages, tools), ensure_ascii=False).encode("utf-8")
        request = urllib.request.Request(
            url=url,
            data=body,
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )

        try:
            with self._opener.open(request, timeout=self.timeout_sec) as response:
                raw_text = response.read().decode("utf-8")
        except LlmError:
            raise
        except urllib.error.HTTPError as exc:
            raise LlmError(f"HTTP_{exc.code}", f"Model endpoint returned HTTP {exc.code}.") from None
        except urllib.error.URLError as exc:
            raise LlmError("NETWORK_ERROR", f"Failed to reach model endpoint: {exc.reason}") from None
        except TimeoutError:
            raise LlmError("TIMEOUT", f"Model call timed out after {self.timeout_sec}s.") from None

        try:
            data = json.loads(raw_text)
        except json.JSONDecodeError as exc:
            raise LlmError("INVALID_JSON", f"Model endpoint returned invalid JSON: {exc.msg}") from None

        return self.parse_response(data)

    @staticmethod
    def parse_response(data: dict[str, Any]) -> ModelReply:
        choices = data.get("choices")
        if not isinstance(choices, list) or not choices:
            raise LlmError("EMPTY_RESPONSE", "Model response contained no choices.")

        choice = choices[0]
        finish_reason_raw = str(choice.get("finish_reason") or "unknown")
        if finish_reason_raw not in ("stop", "tool_calls"):
            raise LlmError(
                "UNEXPECTED_FINISH_REASON",
                f"Rejected model output with finish_reason={finish_reason_raw!r}.",
            )
        finish_reason: FinishReason = finish_reason_raw  # type: ignore[assignment]

        message = choice.get("message") or {}
        content = message.get("content") or ""
        raw_calls = message.get("tool_calls") or []
        parsed_calls: list[ToolCall] = []
        for idx, item in enumerate(raw_calls):
            fn = item.get("function") or {}
            parsed_calls.append(
                ToolCall(
                    call_id=str(item.get("id") or f"call_{idx}"),
                    name=str(fn.get("name") or ""),
                    raw_arguments=str(fn.get("arguments") or "{}"),
                )
            )

        usage = data.get("usage") if isinstance(data.get("usage"), dict) else {}
        return ModelReply(
            content=content,
            tool_calls=tuple(parsed_calls),
            finish_reason=finish_reason,
            usage=usage,
        )
