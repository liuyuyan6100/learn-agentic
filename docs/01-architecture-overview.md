# 01 · 整体 4 层架构图（含嵌入式类比与 DSH 对照）

> 一句话定位：`my-agent` 不是“调一次 API 的脚本”，而是一套**带看门狗、带沙盒、带黑匣子、带扩展接缝的微型智能体内核**。

## 1. 全景 4 层架构图

```mermaid
flowchart TB
    subgraph L1["1. 入口与装配层（开机引导 / BSP 初始化）"]
        CLI["cli.py<br/>统一入口: --offline-demo / --compare / --task"]
        CFG["config.py<br/>加载 .env 与 BudgetLimits 配置"]
    end

    subgraph L2["2. 核心调度层（RTOS 主任务循环）"]
        LOOP["loop.py · run_agent_loop()<br/>while True 决策循环 + finally 黑匣子落盘"]
        PROJ["project_messages(ledger)<br/>上下文投影插槽（当前透传，后续挂载压缩）"]
    end

    subgraph L3["3. 协议与执行层（HAL 驱动抽象层）"]
        direction LR
        subgraph LLM["llm/ · 大模型总线驱动"]
            LLM_BASE["base.py<br/>LLMProvider 协议 + LlmError"]
            LLM_HTTP["openai_compat.py<br/>直连 DeepSeek / 防 302 泄密 / finish_reason 校验"]
            LLM_MOCK["mock.py<br/>离线回放桩 ReplayLLMProvider"]
        end
        subgraph TOOLS["tools/ · 外设工具驱动"]
            TOOL_EXEC["base.py · ToolExecutor<br/>唯一受守卫分发网关"]
            TOOL_FS["filesystem.py<br/>list_files / read_file / write_file"]
            TOOL_WEB["web_search.py<br/>Tavily 检索 (include_answer=False)"]
        end
    end

    subgraph L4["4. 护栏与黑匣子层（Watchdog + Crash Dump）"]
        GUARD["harness/guard.py<br/>路径沙盒 · 参数白名单 · 三档预算 · 异常脱敏"]
        TRACE["harness/trace.py<br/>黑匣子落盘: messages.json / trace_meta.json / answer.md"]
        TYPES["types.py<br/>跨层统一数据结构: Message / ToolCall / ModelReply"]
    end

    CLI --> CFG
    CLI --> LOOP
    LOOP --> PROJ
    PROJ --> LLM_BASE
    LLM_BASE -.实现.-> LLM_HTTP
    LLM_BASE -.实现.-> LLM_MOCK
    LOOP --> TOOL_EXEC
    TOOL_EXEC --> TOOL_FS
    TOOL_EXEC --> TOOL_WEB
    LOOP --> GUARD
    TOOL_EXEC --> GUARD
    TOOL_FS --> GUARD
    LOOP --> TRACE
    TYPES -.通用协议.-> LOOP
    TYPES -.通用协议.-> LLM_BASE
    TYPES -.通用协议.-> TOOL_EXEC
```

---

## 2. 模块职责速查（嵌入式中它就像什么？DSH 里叫什么？）

| `my-agent` 模块 | 一句话职责 | 嵌入式类比 | DeepSeek Harness（DSH）对应包 |
| :--- | :--- | :--- | :--- |
| `types.py` | 定义跨层通用的内部消息/工具结构体 | 内部 CAN/IPC 统一帧协议 | `@deepseek-ai/dsh-llm/src/types.ts` |
| `loop.py` | 驱动「思考 → 调工具 → 记账 → 再思考」闭环 | RTOS 主控状态机 Task | `@deepseek-ai/dsh-agent-loop/src/agent.ts` |
| `project_messages` | 把全量历史账本投影成发给模型的视图 | Raw Flash 日志 → 屏幕/总线只读视图 | `@deepseek-ai/dsh-session-projection` |
| `llm/` | 隔离不同模型厂商的 HTTP 协议与错误码 | 外设 HAL 驱动层（换芯片不改业务） | `@deepseek-ai/dsh-llm` + `dsh-llm-deepseek` |
| `tools/base.py` | 所有工具调用的唯一安检口与错误隔离墙 | 总线仲裁与外设命令网关 | `@deepseek-ai/dsh-tools/src/pipeline.ts` |
| `harness/guard.py` | 路径越界、非法参数、预算看门狗、密钥脱敏 | MPU 内存边界 + 看门狗 + 帧校验 | 权限策略 / 沙盒 / 守卫插件中间件 |
| `harness/trace.py` | 无论成功或熔断，`finally` 必写全量轨迹 | 故障黑匣子 / Crash Dump 写 Flash | `dsh-session-persistence-jsonl` |

---

## 3. 为什么要严格分层？（3 条红线）

```mermaid
flowchart LR
    A["loop.py 调度层"] -- "只认 Message / ModelReply" --> B["LLMProvider 协议"]
    B -- "换模型只换适配器" --> C1["DeepSeek / OpenAI"]
    B -- "免 Key 离线调试" --> C2["ReplayLLMProvider"]
    A -- "绝不直接调文件/网络函数" --> D["ToolExecutor 网关"]
    D -- "先安检再放行" --> E["具体工具 handler"]
```

- **红线 1（协议隔离）**：`loop.py` 里一行 HTTP / JSON 报文拼装都没有，换模型或离线回放只换 `provider` 对象。
- **红线 2（单一安检口）**：循环永远只调用 `executor.execute(call, budget)`，确保 100% 的工具调用都经过白名单、预算和异常脱敏。
- **红线 3（留缝不提前过度设计）**：`project_messages` 在 Step 01 只做 1 行透传，但先把**账本与视图的边界**切出来，后续做上下文裁剪/压缩不用推翻主循环。
