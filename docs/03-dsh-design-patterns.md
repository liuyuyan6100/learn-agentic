# 03 · DeepSeek Harness（DSH）核心设计模式图解

> 为什么 `my-agent` 里会特意写一些“现在看起来多此一举”的结构（比如 `project_messages`、`ToolExecutor` 网关、`LLMProvider` 接口）？
> 因为它们全部是对标 **DeepSeek Harness（`@deepseek-ai/dsh`）工业级设计模式**提前预留的架构接缝。

---

## 1. 模式一：账本与投影视图分离（Event Sourcing + CQRS）

> **这是理解上下文工程（第 3 章）和 DSH 架构最关键的一张图。**

### 为什么不能直接把 `ledger` 传给模型？

- **原始账本（Ledger）**要求：**100% 完整、只追加、永不篡改**（为了事后审计、复盘、回放、断点恢复）。
- **发给模型的请求（Projection View）**要求：**省 Token、可裁剪、可压缩、超长日志要落盘只留摘要、发出去前必须只读防篡改**。
- 这两个需求天生冲突！所以必须**把「存的账本」和「发给模型的视图」切成两层**。

```mermaid
flowchart LR
    subgraph WRITE["写侧：不可变原始账本（Append-Only）"]
        L1["[0] system"]
        L2["[1] user"]
        L3["[2] assistant (tool_calls)"]
        L4["[3] tool (50KB 超长输出)"]
        L5["[4] ... 几十轮历史"]
        L1 --> L2 --> L3 --> L4 --> L5
    end

    subgraph SEAM["投影接缝（纯函数，不改原始账本）"]
        P1["Step 01 · my-agent 当前<br/>passthrough_projection(ledger)<br/>仅返回只读 tuple 副本"]
        P2["Step 08-10 · my-agent 演进<br/>超长输出落盘 + 旧轮次摘要压缩<br/>loop.py 一行不改"]
        P3["DSH 工业版<br/>dsh-session-projection<br/>init + apply(state, event) 纯折叠<br/>+ buildRequest() 调 deriveMessages() + deepFreeze()"]
    end

    subgraph READ["读侧：多个独立视图"]
        V1["发给 LLM 的精简只读请求<br/>(冻结不可篡改)"]
        V2["落盘黑匣子 runs/messages.json<br/>(保留 100% 原始全量)"]
        V3["DSH 客户端 UI / 状态面板<br/>(ProjectionSnapshot)"]
    end

    WRITE --> SEAM
    P1 -.演进.-> P2 -.对标.-> P3
    SEAM --> V1
    WRITE --> V2
    P3 --> V3
```

### 嵌入式类比（一秒记住）

- **账本 `ledger` / DSH `Session`** = 行车记录仪 / 黑匣子里的 **Raw Flash 原始日志**（发生过什么就原样追加，绝不删改）。
- **投影 `project_messages` / DSH `deriveMessages()`** = **仪表盘显示帧 / CAN 发送帧**（从原始状态里实时算出当下该发给屏幕/模型的精简快照，而且用 `deepFreeze()` 锁死只读）。

---

## 2. 模式二：受守卫工具管道（Guarded Pipeline & Fault Isolation）

> 模型生成的工具调用是**不可信外部输入**，绝不能直接 `eval` 或裸调函数，必须经过统一安检流水线。

```mermaid
flowchart LR
    CALL["模型输出 ToolCall<br/>(不可信输入)"] --> G1["1. 注册表查找<br/>存在该工具?"]
    G1 -- "否" --> E_SOFT["返回软错误 JSON<br/>不炸循环"]
    G1 -- "是" --> G2["2. 预算看门狗<br/>BudgetGuard"]
    G2 -- "超总上限" --> E_HARD["抛 BudgetExceededError<br/>硬熔断"]
    G2 -- "超搜索上限" --> E_SOFT
    G2 -- "通过" --> G3["3. 参数帧白名单<br/>validate_arguments()"]
    G3 -- "缺参/多余参数/非JSON" --> E_SOFT
    G3 -- "通过" --> G4["4. 沙盒与执行<br/>resolve_safe_path + handler()"]
    G4 -- "越界/禁覆写/运行报错" --> E_SAN["sanitize_error() 脱敏<br/>擦除 sk-/Bearer 密钥"] --> E_SOFT
    G4 -- "成功" --> OK["返回 ok=true, data=...<br/>写入 ledger"]
```

### 对照 DSH `ToolExecutionPipeline`（`dsh-tools/src/pipeline.ts`）

```mermaid
flowchart LR
    D0["ToolCall"] --> D1["source.get / reject<br/>查定义与前置拒绝"]
    D1 --> D2["tools/pre-execute<br/>插件钩子拦截"]
    D2 --> D3["User Approval<br/>高危操作人工审批"]
    D3 --> D4["JSON Schema 校验<br/>+ 并发/独占调度"]
    D4 --> D5["tools/execute<br/>沙盒执行本体"]
    D5 --> D6["tools/post-execute<br/>结果投影与裁剪"]
    D6 --> D7["ToolExecutionResult<br/>结算回写 Session"]
```

- **看懂演进关系**：`my-agent` Step 01 的 `ToolExecutor` 就是 DSH `ToolExecutionPipeline` 的**白盒最小骨架**；后续 Step 03 加「4 级权限审批」、Step 09 加「超长结果落盘」、Step 11 加「插件 Hook」，都是往这条管道里按顺序插关卡，**主循环 `loop.py` 完全不用动**。

---

## 3. 模式三：协议适配器（Adapter Pattern）

> 循环只讲“普通话”（`Message` / `ModelReply` / `LlmError`），各家大模型的“方言”（HTTP JSON 字段、错误格式）全部封在 `llm/` 适配器里。

```mermaid
flowchart LR
    LOOP["loop.py<br/>只认 Message / ModelReply"] --> PROTO["LLMProvider 协议接口"]
    PROTO --> A1["OpenAICompatProvider<br/>直连 DeepSeek / OpenAI<br/>+ NoRedirectHandler<br/>+ finish_reason 强校验"]
    PROTO --> A2["ReplayLLMProvider<br/>零成本离线回放测试"]
    PROTO -.未来可扩展.-> A3["Responses / Ollama 适配器<br/>(DSH: dsh-llm-deepseek / dsh-llm-pi-ai)"]
```

---

## 4. 模式四：看门狗 + 无条件黑匣子（Watchdog & Flight Recorder）

> Agent 最大的工程风险不是“答得不够好”，而是**死循环烧钱**和**死后查无此人**。

```mermaid
flowchart TD
    subgraph WDG["三档看门狗（分层止损）"]
        W1["max_model_calls = 6<br/>防推理死循环 → 硬熔断"]
        W2["max_tool_calls = 8<br/>防外部动作失控 → 硬熔断"]
        W3["max_search_calls = 4<br/>防检索过度 → 软降级收尾"]
    end

    subgraph REC["finally 无条件黑匣子"]
        R1["runs/时间戳/messages.json<br/>完整对话与工具账本"]
        R2["runs/时间戳/trace_meta.json<br/>status + budget + error"]
        R3["runs/时间戳/answer.md<br/>最终交付正文"]
    end

    WDG -- "无论正常结束还是熔断抛错" --> REC
```

---

## 5. 五大设计模式全景映射总表（一张表串起当前与未来）

| 设计模式 | 解决的核心痛点 | `my-agent` Step 01 埋下的接缝 | DSH 工业级完整形态 | 后续在哪一步展开 |
| :--- | :--- | :--- | :--- | :--- |
| **1. Event Sourcing + Projection（CQRS）** | 全量留痕 vs 上下文窗口有限的矛盾 | `ledger` + `project_messages(ledger)` | `dsh-session` + `dsh-session-projection` + `deepFreeze()` | Step 08–10（投影裁剪 / 大输出落盘 / 6 段压缩） |
| **2. Guarded Pipeline（守卫管道）** | 模型输入不可信、单点错误不能炸主循环 | `ToolExecutor.execute()` + `GuardrailError` | `dsh-tools/src/pipeline.ts`（pre/approval/exec/post） | Step 02–04（5 道护栏 / 4 级权限 / 文件指纹锁） |
| **3. Protocol Adapter（协议适配器）** | 换模型、改协议、做离线回测不能改内核 | `LLMProvider` + `types.py` + `LlmError` | `dsh-llm` + `dsh-llm-deepseek` + `dsh-llm-retry` | 已在 Step 01 落地，后续按需扩展流式/重试 |
| **4. Watchdog & Flight Recorder** | 防止失控烧钱 + 失败现场 100% 可复盘 | `BudgetGuard` + `finally: save_run_trace()` | `AbortController` + `live.settle()` + JSONL 持久化 | Step 02（护栏实测）+ Step 05（中断自愈） |
| **5. Plugin / Hook Seam（扩展点总线）** | 加新能力时避免把主循环改成面条代码 | `project_messages` 函数插槽 + `RegisteredTool` | `@deepseek-ai/cordis` 事件与中间件总线 | Step 11（插件 Hook 层） |
