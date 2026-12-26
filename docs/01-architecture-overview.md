# 01 · 整体 4 层架构图（含嵌入式类比与 DSH 对照）

> 一句话定位：`my-agent` 不是“调一次 API 的脚本”，而是一套**带看门狗、带沙盒、带黑匣子、带扩展接缝的微型智能体内核**。

## 1. 全景 4 层架构图

![my-agent 四层内核分层架构全景图](./assets/01-architecture-layers.svg)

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

## 3. 为什么要严格分层？（3 条架构红线）

![为什么要严格分层：三条不可逾越的架构红线](./assets/01-layer-boundaries.svg)

- **红线 1（协议隔离）**：`loop.py` 里一行 HTTP / JSON 报文拼装都没有，换模型或离线回放只换 `provider` 对象。
- **红线 2（单一安检口）**：循环永远只调用 `executor.execute(call, budget)`，确保 100% 的工具调用都经过白名单、预算和异常脱敏。
- **红线 3（留缝不提前过度设计）**：`project_messages` 在 Step 01 只做 1 行透传，但先把**账本与视图的边界**切出来，后续做上下文裁剪/压缩不用推翻主循环。
