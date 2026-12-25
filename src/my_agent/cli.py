"""CLI entrypoint for my-agent (single codebase for both learning and practice)."""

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
from my_agent.types import ModelReply, RunResult, ToolCall

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")


def _execute_offline_loop(config: AgentConfig, *, task: str) -> RunResult:
    """Run a 3-turn white-box Agent Loop locally through the real kernel with zero API calls."""
    config.workspace.mkdir(parents=True, exist_ok=True)
    demo_search = lambda query, max_results: [
        {
            "title": "DeepSeek 智能体核心设计原则",
            "url": "https://api-docs.deepseek.com/",
            "snippet": f"围绕「{query}」的工程结论：核心循环决定多步决策节奏，安全护栏守住执行与预算红线。",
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
                    raw_arguments=json.dumps(
                        {"query": "DeepSeek Agent Loop Guardrails", "max_results": 1}
                    ),
                ),
            ),
        ),
        ModelReply(
            content=(
                "【离线闭环演示完成】\n"
                "1. 已扫描工作区并读取 `sample_note.md`，所有文件访问均受 `workspace/` 沙盒约束。\n"
                "2. 已执行 1 次模拟 `web_search`（强制 `include_answer=False`），获取原始链接与摘要。\n"
                "3. 完整 3 轮消息账本与三档预算用量（`budget`）已落盘至黑匣子目录。"
            ),
            finish_reason="stop",
        ),
    ]

    return run_agent_loop(
        task=task,
        provider=ReplayLLMProvider(scripted_replies),
        executor=executor,
        budget_limits=config.budget,
        runs_dir=config.runs_dir,
    )


def _run_offline_demo(config: AgentConfig) -> int:
    """Demonstrate a full 3-turn Agent Loop locally with zero API calls."""
    result = _execute_offline_loop(
        config,
        task="检查工作区资料并结合外部检索总结 My-Agent 的核心安全红线。",
    )
    print(result.answer)
    print(f"\n[预算统计] {json.dumps(result.budget, ensure_ascii=False)}")
    print(f"[黑匣子轨迹] {result.run_dir}")
    return 0


def _run_compare_demo(config: AgentConfig) -> int:
    """Compare single-turn plain chat vs the real my_agent core loop (zero API calls)."""
    task = "检查工作区资料并结合外部检索总结 My-Agent 的核心安全红线。"

    print("=" * 68)
    print("【对照 A · 没有循环（普通单轮纯聊天）】")
    print("=" * 68)
    print(f"用户任务：{task}")
    print("模型回复：我无法直接查看你电脑上的工作区目录，也无法读取本地文件或联网核实。")
    print("          请你把文件内容复制粘贴到对话框里，我再帮你总结。")
    print("执行统计：model_calls=1 | tool_calls=0 | search_calls=0 | 黑匣子留痕=无")

    print("\n" + "=" * 68)
    print("【对照 B · 使用 my_agent 核心循环（src/my_agent/loop.py）】")
    print("=" * 68)
    print(f"用户任务：{task}")
    result = _execute_offline_loop(config, task=task)
    print(result.answer)
    print(f"\n[预算统计] {json.dumps(result.budget, ensure_ascii=False)}")
    print(f"[黑匣子轨迹] {result.run_dir}")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="my-agent",
        description="My-Agent CLI（教学与实战统一的纯 Python DeepSeek 智能体内核）",
    )
    parser.add_argument("--task", type=str, help="要交给 Agent 执行的任务指令（读取 .env 真实模型）")
    parser.add_argument(
        "--offline-demo",
        action="store_true",
        help="无需 API Key，运行本地 3 轮离线闭环演示并生成含 budget 的黑匣子轨迹",
    )
    parser.add_argument(
        "--compare",
        action="store_true",
        help="无需 API Key，一键对比「单轮纯聊天 vs my_agent 核心循环」并留痕",
    )
    parser.add_argument(
        "--workspace",
        type=Path,
        default=None,
        help="覆盖默认工作区沙盒目录",
    )
    parser.add_argument(
        "--runs-dir",
        type=Path,
        default=None,
        help="覆盖默认黑匣子轨迹保存目录",
    )
    args = parser.parse_args(argv)

    config = AgentConfig.from_env()
    if args.workspace is not None or args.runs_dir is not None:
        config = AgentConfig(
            api_base=config.api_base,
            api_key=config.api_key,
            model=config.model,
            workspace=args.workspace.resolve() if args.workspace is not None else config.workspace,
            runs_dir=args.runs_dir.resolve() if args.runs_dir is not None else config.runs_dir,
            tavily_api_key=config.tavily_api_key,
            http_timeout_sec=config.http_timeout_sec,
            budget=config.budget,
        )

    if args.compare:
        return _run_compare_demo(config)

    if args.offline_demo:
        return _run_offline_demo(config)

    if not args.task:
        parser.error("请提供 --task '...'，或先运行 --offline-demo / --compare 体验本地闭环。")

    if not config.api_key or config.api_key == "replace-with-your-key":
        raise RuntimeError(
            "未检测到有效 AGENT_API_KEY。请先复制 `.env.example` 为 `.env` 并填入 DeepSeek / OpenAI 兼容 API Key，"
            "或先运行 `--offline-demo` / `--compare` 免 Key 体验。"
        )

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
