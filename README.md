# my-agent

从 0 用纯 Python 打造的个人 Agent 内核，紧跟《How-Agentic：从零开始设计智能体》按章演进，并以本机工业级实现 DeepSeek Harness（DSH）作为只读源码对照样本。

## 演进路线（Route C）

| 版本 | 对应章节 | 核心目标 | DSH 工业对照样本 |
| :--- | :--- | :--- | :--- |
| **v0.1**（当前） | 第 01 章 · 认识智能体 | 干净通用底座：白盒 Agent Loop + 提供方无关协议层 + 5 道 Harness 防线 + 通用工具闭环（文件读写/联网搜索）+ 离线回放测试 | `dsh-agent-loop`, `dsh-llm` |
| **v0.2** | 第 02 章 · 工具与执行 | Tool Registry、超时与容错恢复、MCP 接入、Skills 按需加载 | `dsh-tools`, `dsh-mcp-client`, `dsh-skill` |
| **v0.3** | 第 03 章 · 理解上下文 | 持久化账本与投影视图分离（`project_messages`）、大输出落盘、裁剪/压缩/原文回读、轻量插件 Hook | `dsh-session-projection`, `dsh-spill`, `dsh-compaction-*`, `cordis` |
| **v0.4** | 第 04 章 · 知识与记忆 | 本地知识检索（RAG）与跨会话记忆及依据溯源 | 记忆与检索扩展 |

## 快速开始

```bash
# 1. 跑单元测试（验证 5 道护栏 + 多轮离线回放）
uv run pytest

# 2. 运行离线三轮闭环演示（无需 API Key，生成黑匣子轨迹 runs/）
uv run my-agent --offline-demo

# 3. 接入真实 OpenAI-Compatible 模型运行
cp .env.example .env
# 在 .env 中填入 AGENT_API_BASE / AGENT_API_KEY / AGENT_MODEL
uv run my-agent --task "先列出工作区文件，读取 sample_note.md，然后把要点总结写入 summary.md"
```

## 架构与 DSH 对照

详见 [`docs/v0.1-vs-dsh.md`](docs/v0.1-vs-dsh.md)。
