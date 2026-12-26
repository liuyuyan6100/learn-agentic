# 03 · DeepSeek Harness（DSH）核心设计模式图解

> 为什么 `my-agent` 里会特意写一些“现在看起来多此一举”的结构（比如 `project_messages`、`ToolExecutor` 网关、`LLMProvider` 接口）？
> 因为它们全部是对标 **DeepSeek Harness（`@deepseek-ai/dsh`）工业级设计模式**提前预留的架构接缝。

---

## 1. 模式一：账本与投影视图分离（Event Sourcing + CQRS）

> **这是理解上下文工程与 DSH 架构最关键的一张图。**

### 为什么不能直接把 `ledger` 传给模型？

- **原始账本（Ledger）**要求：**100% 完整、只追加、永不篡改**（为了事后审计、复盘、回放、断点恢复）。
- **发给模型的请求（Projection View）**要求：**省 Token、可裁剪、可压缩、超长日志要落盘只留摘要、发出去前必须只读防篡改**。
- 这两个需求天生冲突！所以必须**把「存的账本」和「发给模型的视图」切成两层**。

![模式一：原始账本与投影视图分离（Event Sourcing + CQRS）](./assets/03-ledger-vs-projection.svg)

### 嵌入式类比（一秒记住）

- **账本 `ledger` / DSH `Session`** = 行车记录仪 / 黑匣子里的 **Raw Flash 原始日志**（发生过什么就原样追加，绝不删改）。
- **投影 `project_messages` / DSH `deriveMessages()`** = **仪表盘显示帧 / CAN 发送帧**（从原始状态里实时算出当下该发给屏幕/模型的精简快照，而且用 `deepFreeze()` 锁死只读）。

---

## 2. 模式二：受守卫工具管道（Guarded Pipeline & Fault Isolation）

> 模型生成的工具调用是**不可信外部输入**，绝不能直接 `eval` 或裸调函数，必须经过统一安检流水线。

![模式二：受守卫工具管道（Step 01 骨架 vs DSH 工业管线对齐）](./assets/03-guarded-tool-pipeline.svg)

- **看懂演进关系**：`my-agent` Step 01 的 `ToolExecutor` 就是 DSH `ToolExecutionPipeline` 的**白盒最小骨架**；后续 Step 03 加「4 级权限审批」、Step 09 加「超长结果落盘」、Step 11 加「插件 Hook」，都是往这条管道里按顺序插关卡，**主循环 `loop.py` 完全不用动**。

---

## 3. 模式三 & 模式四：协议适配器 + 看门狗与无条件黑匣子

> - **协议适配器（Adapter）**：循环只讲“普通话”（`Message` / `ModelReply` / `LlmError`），各家大模型的“方言”全部封在 `llm/` 适配器里。
> - **看门狗 + 无条件黑匣子**：Agent 最大的工程风险不是“答得不够好”，而是**死循环烧钱**和**死后查无此人**。

![模式三 & 模式四：协议适配器 + 看门狗与无条件黑匣子](./assets/03-adapter-and-watchdog.svg)

---

## 4. 五大设计模式全景映射总表（一张表串起当前与未来）

| 设计模式 | 解决的核心痛点 | `my-agent` Step 01 埋下的接缝 | DSH 工业级完整形态 | 后续在哪一步展开 |
| :--- | :--- | :--- | :--- | :--- |
| **1. Event Sourcing + Projection（CQRS）** | 全量留痕 vs 上下文窗口有限的矛盾 | `ledger` + `project_messages(ledger)` | `dsh-session` + `dsh-session-projection` + `deepFreeze()` | Step 08–10（投影裁剪 / 大输出落盘 / 6 段压缩） |
| **2. Guarded Pipeline（守卫管道）** | 模型输入不可信、单点错误不能炸主循环 | `ToolExecutor.execute()` + `GuardrailError` | `dsh-tools/src/pipeline.ts`（pre/approval/exec/post） | Step 02–04（5 道护栏 / 4 级权限 / 文件指纹锁） |
| **3. Protocol Adapter（协议适配器）** | 换模型、改协议、做离线回测不能改内核 | `LLMProvider` + `types.py` + `LlmError` | `dsh-llm` + `dsh-llm-deepseek` + `dsh-llm-retry` | 已在 Step 01 落地，后续按需扩展流式/重试 |
| **4. Watchdog & Flight Recorder** | 防止失控烧钱 + 失败现场 100% 可复盘 | `BudgetGuard` + `finally: save_run_trace()` | `AbortController` + `live.settle()` + JSONL 持久化 | Step 02（护栏实测）+ Step 05（中断自愈） |
| **5. Plugin / Hook Seam（扩展点总线）** | 加新能力时避免把主循环改成面条代码 | `project_messages` 函数插槽 + `RegisteredTool` | `@deepseek-ai/cordis` 事件与中间件总线 | Step 11（插件 Hook 层） |
