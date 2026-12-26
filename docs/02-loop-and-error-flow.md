# 02 · 核心循环流程图、异常分流决策树与 3 轮调试时序图

> 这篇彻底讲清两个最容易绕晕的问题：
> 1. **异常来了到底该「告诉模型让它改」，还是「立刻停机熔断」？**
> 2. **跑 `--offline-demo` 时，代码每一行到底怎么走、`ledger` 和 `budget` 怎么变？**

---

## 1. 主循环三泳道工程流程图（对应 `src/my_agent/loop.py`）

> 采用工程三泳道布局，把**正常决策闭环**、**工具软回传环**与**硬熔断停机总线**清晰隔开，底部 `finally` 兜底区保证任何出口 100% 写黑匣子。

![run_agent_loop() 主循环三泳道工程流程图](./assets/02-agent-loop-flowchart.svg)

---

## 2. 核心难点拆解：异常分流决策树（软回传 vs 硬熔断）

> **一句话记住判断标准**：
> **“模型换个参数或少查一次还能自己救回来” → 走通道 A 软回传（继续循环）**；
> **“再跑下去会失控烧钱、结果残缺或通道不可信” → 走通道 B 硬熔断（立刻停机）**。

![异常分流决策树：软回传自愈 vs 硬熔断停机](./assets/02-error-routing-tree.svg)

### 嵌入式视角一眼对照

| 故障类型 | `my-agent` 做法 | 嵌入式工程类比 | DSH 工业实现对照 |
| :--- | :--- | :--- | :--- |
| **软回传**（`GuardrailError` / 搜索软上限） | 不抛崩溃异常，返回 `{"ok": false, "error": "..."}` 给模型 | 外设驱动返回 `EPERM / EAGAIN` 状态码，主控任务走降级逻辑，不重启 MCU | `dsh-tools/src/pipeline.ts`：单工具拒绝/校验失败结算为该次 `ToolExecutionResult`，继续本轮推理 |
| **硬熔断**（`BudgetExceededError` / `LlmError`） | 立刻 `raise` 跳出 `while True`，`finally` 写黑匣子后退出 | 硬件 Watchdog 溢出或 Bus HardFault，写完 Crash Dump 立即复位停机 | `dsh-agent-loop/src/agent.ts`：`AbortSignal` 取消或重试耗尽抛出 `LlmError`，先 `live.settle()` 落盘再中止 Turn |

---

## 3. `--offline-demo` 3 轮闭环 UML 时序图（对着按 `F5` 单步看）

![--offline-demo 三轮完整闭环 UML 时序图](./assets/02-offline-demo-sequence.svg)

---

## 4. VS Code `F5` 推荐断点地图（只打 4 个断点就全通）

| 断点位置 | 观察变量 | 你会看到什么 |
| :--- | :--- | :--- |
| `src/my_agent/loop.py:57` | `len(ledger)`, `budget.state` | 每一轮进入模型前，账本怎么从 `2 → 5 → 7` 增长、模型预算如何扣减 |
| `src/my_agent/loop.py:69` | `reply.tool_calls`, `reply.finish_reason` | 前两轮有 `tool_calls` 进入泳道 2，第 3 轮为空触发 `break` 正常收尾 |
| `src/my_agent/tools/base.py:47` | `call.name`, `call.raw_arguments`, `budget.state` | 工具安检口如何查注册表、扣预算、验白名单、隔离软/硬异常 |
| `src/my_agent/loop.py:93` | `status`, `error_text`, `budget.state` | 不管正常结束还是硬熔断，最后都 100% 会走进 `finally` 写黑匣子 |
