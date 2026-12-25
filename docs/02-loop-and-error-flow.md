# 02 · 核心循环流程图、异常分流决策树与 3 轮调试时序图

> 这篇彻底讲清两个最容易绕晕的问题：
> 1. **异常来了到底该「告诉模型让它改」，还是「立刻停机熔断」？**
> 2. **跑 `--offline-demo` 时，代码每一行到底怎么走、`ledger` 和 `budget` 怎么变？**

---

## 1. 主循环核心流程图（对应 `src/my_agent/loop.py`）

```mermaid
flowchart TD
    START(["开始: run_agent_loop()"]) --> INIT["初始化账本 ledger = [system, user]<br/>初始化看门狗 BudgetGuard"]
    INIT --> WDG1{"budget.consume_model_call()<br/>模型调用次数达硬上限?"}

    WDG1 -- "是 (>= max_model_calls)" --> HARD_TRIP["抛出 BudgetExceededError<br/>硬熔断跳出循环"]
    WDG1 -- "否 (model_calls + 1)" --> PROJ["request_view = project_messages(ledger)<br/>从账本派生只读请求视图"]
    PROJ --> LLM["reply = provider.complete(request_view, specs)<br/>请求模型 / 校验 302 与 finish_reason"]

    LLM -- "网络/鉴权/截断异常<br/>LlmError" --> HARD_TRIP
    LLM -- "正常返回 ModelReply" --> REC_A["追加 assistant 消息到 ledger"]
    REC_A --> CHECK_TC{"reply.tool_calls 为空?"}

    CHECK_TC -- "是（模型决定收尾）" --> CHECK_EMPTY{"reply.content 非空?"}
    CHECK_EMPTY -- "否" --> HARD_TRIP
    CHECK_EMPTY -- "是" --> DONE["status = 'completed'<br/>break 正常结束"]

    CHECK_TC -- "否（模型要调工具）" --> EXEC["遍历 tool_calls:<br/>output = executor.execute(call, budget)"]
    EXEC -- "硬熔断: BudgetExceededError" --> HARD_TRIP
    EXEC -- "正常结果 OR 软错误 JSON" --> REC_T["追加 tool 结果到 ledger<br/>(role='tool', content=output)"]
    REC_T --> WDG1

    HARD_TRIP --> CATCH["except Exception:<br/>status = 'failed', 记录 error_text<br/>向上继续 raise"]
    DONE --> FINALLY
    CATCH --> FINALLY["finally（无论成败必执行）:<br/>save_run_trace() 落盘黑匣子<br/>messages.json + trace_meta.json"]
    FINALLY --> END(["结束"])
```

---

## 2. 核心难点拆解：异常分流决策树（软回传 vs 硬熔断）

> **一句话记住判断标准**：
> **“模型换个参数或少查一次还能自己救回来” → 走软回传（继续循环）**；
> **“再跑下去会失控烧钱、结果残缺或通道不可信” → 走硬熔断（立刻停机）**。

```mermaid
flowchart LR
    ERR["执行中遇到问题"] --> Q1{"属于哪类故障?"}

    subgraph SOFT["通道 A：软拦截 / 软降级（循环继续）"]
        S1["未知工具名"]
        S2["搜索次数用尽<br/>(max_search_calls)"]
        S3["参数 JSON/白名单错<br/>路径越界 / 默认禁覆写<br/>(GuardrailError)"]
        S4["单个工具内部报错<br/>(Exception 经脱敏)"]
        S_ACT["ToolExecutor 捕获<br/>封装成 JSON:<br/>ok=false, error='...'"]
        S_RES["写入 ledger (role='tool')<br/>下一轮交给模型纠错或降级收尾"]
        S1 --> S_ACT
        S2 --> S_ACT
        S3 --> S_ACT
        S4 --> S_ACT
        S_ACT --> S_RES
    end

    subgraph HARD["通道 B：硬熔断 / 硬停机（循环终止）"]
        H1["模型总轮数超上限<br/>(max_model_calls)"]
        H2["工具总次数超上限<br/>(max_tool_calls)"]
        H3["HTTP 302 重定向泄密风险<br/>401/断网/超时<br/>finish_reason='length' 截断<br/>(LlmError)"]
        H_ACT["直接 raise 穿透 while True<br/>进入 except 标记 failed"]
        H_RES["finally 必落盘黑匣子<br/>人工介入排查"]
        H1 --> H_ACT
        H2 --> H_ACT
        H3 --> H_ACT
        H_ACT --> H_RES
    end

    Q1 -- "局部可控 · 模型可自愈" --> SOFT
    Q1 -- "全局失控 · 不可信/超预算" --> HARD
```

### 嵌入式视角一眼对照

| 故障类型 | `my-agent` 做法 | 嵌入式工程类比 | DSH 工业实现对照 |
| :--- | :--- | :--- | :--- |
| **软回传**（`GuardrailError` / 搜索软上限） | 不抛崩溃异常，返回 `{"ok": false, "error": "..."}` 给模型 | 外设驱动返回 `EPERM / EAGAIN` 状态码，主控任务走降级逻辑，不重启 MCU | `dsh-tools/src/pipeline.ts`：单工具拒绝/校验失败结算为该次 `ToolExecutionResult`，继续本轮推理 |
| **硬熔断**（`BudgetExceededError` / `LlmError`） | 立刻 `raise` 跳出 `while True`，`finally` 写黑匣子后退出 | 硬件 Watchdog 溢出或 Bus HardFault，写完 Crash Dump 立即复位停机 | `dsh-agent-loop/src/agent.ts`：`AbortSignal` 取消或重试耗尽抛出 `LlmError`，先 `live.settle()` 落盘再中止 Turn |

---

## 3. `--offline-demo` 3 轮闭环时序图（对着按 `F5` 单步看）

```mermaid
sequenceDiagram
    autonumber
    participant CLI as cli.py
    participant LOOP as loop.py<br/>(ledger 长度)
    participant WDG as BudgetGuard<br/>(model / tool / search)
    participant LLM as ReplayLLMProvider
    participant EXEC as ToolExecutor<br/>+ 沙盒工具
    participant TRACE as save_run_trace

    CLI->>LOOP: run_agent_loop(task) [ledger=2: system, user]

    rect rgb(238, 246, 255)
        Note over LOOP,EXEC: 第 1 轮：探索本地工作区
        LOOP->>WDG: consume_model_call() -> (1 / 0 / 0)
        LOOP->>LLM: complete(project_messages(ledger))
        LLM-->>LOOP: tool_calls: [list_files, read_file("sample_note.md")]
        Note right of LOOP: ledger 追加 assistant [len=3]
        LOOP->>EXEC: execute(list_files) -> check_tool_call (1 / 1 / 0)
        EXEC-->>LOOP: {ok: true, data: [sample_note.md]} [len=4]
        LOOP->>EXEC: execute(read_file) -> check_tool_call (1 / 2 / 0)
        EXEC-->>LOOP: {ok: true, data: "文件内容..."} [len=5]
    end

    rect rgb(242, 251, 244)
        Note over LOOP,EXEC: 第 2 轮：发起外部检索
        LOOP->>WDG: consume_model_call() -> (2 / 2 / 0)
        LOOP->>LLM: complete(project_messages(ledger))
        LLM-->>LOOP: tool_calls: [web_search("DeepSeek Agent Loop Guardrails")]
        Note right of LOOP: ledger 追加 assistant [len=6]
        LOOP->>EXEC: execute(web_search) -> check_tool_call (2 / 3 / 1)
        EXEC-->>LOOP: {ok: true, data: [{title, url, snippet}]} [len=7]
    end

    rect rgb(255, 248, 236)
        Note over LOOP,TRACE: 第 3 轮：汇总收尾 + 黑匣子落盘
        LOOP->>WDG: consume_model_call() -> (3 / 3 / 1)
        LOOP->>LLM: complete(project_messages(ledger))
        LLM-->>LOOP: finish_reason="stop", 无 tool_calls, 返回最终正文
        Note right of LOOP: ledger 追加 assistant [len=8], break 退出循环
        LOOP->>TRACE: finally 落盘 runs/时间戳/
        TRACE-->>CLI: 返回 RunResult(answer, ledger, budget, run_dir)
    end
```

---

## 4. VS Code `F5` 推荐断点地图（只打 4 个断点就全通）

| 断点位置 | 观察变量 | 你会看到什么 |
| :--- | :--- | :--- |
| `src/my_agent/loop.py:60` | `len(ledger)`, `budget.state` | 每一轮进入模型前，账本怎么从 `2 → 5 → 7` 增长 |
| `src/my_agent/loop.py:71` | `reply.tool_calls`, `reply.finish_reason` | 前两轮有 `tool_calls` 继续转，第 3 轮为空触发 `break` |
| `src/my_agent/tools/base.py:50` | `call.name`, `call.raw_arguments`, `budget.state` | 工具安检口如何扣预算、验白名单、隔离异常 |
| `src/my_agent/loop.py:94` | `status`, `error_text`, `budget.state` | 不管成功还是熔断，最后都一定会走进这里写黑匣子 |
