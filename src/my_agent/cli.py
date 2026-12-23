"""CLI entrypoint for my-agent v0.1."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from my_agent.config import AgentConfig
from my_agent.llm.mock import ReplayLLMProvider
from my_agent.llm.openai_compat import OpenAICompatProvider
from my_agent.loop import run_agent_loop
from my_agent.tools.base import ToolExecutor
from my_agent.tools.filesystem import make_filesystem_tools
from my_agent.tools.web_search import make_web_search_tool
from my_agent.types import ModelReply, ToolCall


def _run_offline_demo(config: AgentConfig) -> int:
    """Demonstrate a full 3-turn Agent Loop locally with zero API calls."""
    config.workspace.mkdir(parents=True, exist_ok=True)
    demo_search = lambda query, max_results: [
        {
            "title": "How-Agentic 第 1 章：认识智能体",
            "url": "https://datawhalechina.github.io/how-agentic/zh/#chapter01",
            "snippet": f"围绕「{query}」的核心结论：Loop 决定思考节奏，Harness 守住执行与预算红线。",
        }
    ][:max_results]

    tools = [
        *make_filesystem_tools(config.workspace),
        make_web_search_tool(backend=demo_search),
    ]
    executor = ToolExecutor(tools)

    scripted_replies = [
        ModelReply(
            content="",
            finish_reason="tool_calls",
            tool_calls=(
                ToolCall(call_id="call_1", name="list_files", raw_arguments="{}"),
                ToolCall(
                    call_id="call_2",
                    name="read_file",
                    raw_arguments=json.dumps({"path": "sample_note.md"}),
                ),
            ),
        ),
        ModelReply(
            content="",
            finish_reason="tool_calls",
            tool_calls=(
                ToolCall(
                    call_id="call_3",
                    name="web_search",
                    raw_arguments=json.dumps({"query": "How-Agentic Agent Harness", "max_results": 1}),
                ),
            ),
        ),
        ModelReply(
            content=(
                "【v0.1 离线闭环演示完成】\n"
                "1. 已扫描工作区并读取 `sample_note.md`，确认所有文件访问受限于 `workspace/` 沙盒。\n"
                "2. 已执行 1 次模拟 `web_search`（强制 `include_answer=False`），拿到原始链接与摘要。\n"
                "3. 完整 3 轮消息账本与三档预算用量已落盘至黑匣子目录。"
            ),
            finish_reason="stop",
        ),
    ]

    result = run_agent_loop(
        task="检查工作区资料并结合外部检索总结 My-Agent v0.1 的核心红线。",
        provider=ReplayLLMProvider(scripted_replies),
        executor=executor,
        budget_limits=config.budget,
        runs_dir=config.runs_dir,
    )
    print(result.answer)
    print(f"\n[预算统计] {json.dumps(result.budget, ensure_ascii=False)}")
    print(f"[黑匣子轨迹] {result.run_dir}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="my-agent", description="My-Agent v0.1 CLI")
    parser.add_argument("--task", type=str, help="要交给 Agent 执行的任务指令")
    parser.add_argument(
        "--offline-demo",
        action="store_true",
        help="无需 API Key，运行本地 3 轮离线闭环演示并生成黑匣子轨迹",
    )
    parser.add_argument(
        "--workspace",
        type=Path,
        default=None,
        help="覆盖默认工作区沙盒目录",
    )
    args = parser.parse_args(argv)

    config = AgentConfig.from_env()
    if args.workspace is not None:
        config = AgentConfig(
            api_base=config.api_base,
            api_key=config.api_key,
            model=config.model,
            workspace=args.workspace.resolve(),
            runs_dir=config.runs_dir,
            tavily_api_key=config.tavily_api_key,
            http_timeout_sec=config.http_timeout_sec,
            budget=config.budget,
        )

    if args.offline_demo:
        return _run_offline_demo(config)

    if not args.task:
        parser.error("请提供 --task '...'，或先运行 --offline-demo 体验本地闭环。")

    tools = [
        *make_filesystem_tools(config.workspace),
        make_web_search_tool(
            tavily_api_key=config.tavily_api_key,
            timeout_sec=config.http_timeout_sec,
        ),
    ]
    provider = OpenAICompatProvider(
        api_base=config.api_base,
        api_key=config.api_key,
        model=config.model,
        timeout_sec=config.http_timeout_sec,
    )
    result = run_agent_loop(
        task=args.task,
        provider=provider,
        executor=ToolExecutor(tools),
        budget_limits=config.budget,
        runs_dir=config.runs_dir,
    )
    print(result.answer)
    print(f"\n[预算统计] {json.dumps(result.budget, ensure_ascii=False)}")
    print(f"[黑匣子轨迹] {result.run_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
