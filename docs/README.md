# learn-agentic 图解学习文档导航

> 专为**看图理解代码架构**整理，全程**先图后表、少文字**，每篇聚焦一个核心问题，并同步对照 **嵌入式工程思维** 与 **DeepSeek Harness（DSH）工业设计模式**。

## 推荐阅读顺序

| 序号 | 文档 | 解决什么问题 | 核心图表 |
| :---: | :--- | :--- | :--- |
| **01** | [01-architecture-overview.md](./01-architecture-overview.md) | 整个项目 4 层代码怎么分层？每个文件管什么？ | 4 层系统架构图 + 嵌入式/DSH 映射表 |
| **02** | [02-loop-and-error-flow.md](./02-loop-and-error-flow.md) | 主循环怎么转？异常为什么分「软回传」和「硬熔断」？断点打在哪？ | 主循环流程图 + 异常分流决策树 + 3 轮时序图 |
| **03** | [03-dsh-design-patterns.md](./03-dsh-design-patterns.md) | 为什么要有 `project_messages` 投影插槽？和 DSH 的设计模式怎么一一对应？ | 账本/投影分离图 + 守卫管道图 + DSH 五大模式总览 |
| **附** | [v0.1-vs-dsh.md](./v0.1-vs-dsh.md) | `my-agent` v0.1 与 DSH 源码逐模块对照清单 | 源码文件级映射表 |

## 阅读方式建议

- **GitHub 网页直接看（最省事）**：GitHub 原生渲染全部 Mermaid 架构图与流程图，点开文件即可直接看图。
- **VS Code 本地看**：安装官方推荐扩展 `Markdown Preview Mermaid Support`（或 `Mermaid Chart`），打开任意文档按 `Ctrl+Shift+V`（macOS 为 `Cmd+Shift+V`）即可实时渲染。
- **边看图边按 `F5` 调试**：看完 `02` 里的断点地图后，直接在 VS Code 选「离线闭环演示（免 API Key）」按 `F5`，对照流程图走一遍 3 轮循环。
