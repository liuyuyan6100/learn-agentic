# learn-agentic 图解学习文档导航

> 专为**看图理解代码架构**整理，全程**先图后表、少文字**，每篇聚焦一个核心问题，并同步对照 **嵌入式工程思维** 与 **DeepSeek Harness（DSH）工业设计模式**。
>
> 所有架构图、三泳道流程图、异常决策树与 UML 时序图均已升级为**高清矢量工程 SVG**（存放在 `docs/assets/`，自带纯白底板与语义配色、适配深浅色主题），在 GitHub、VS Code 与手机端**免插件原生秒开**。

## 推荐阅读顺序

| 序号 | 文档 | 解决什么问题 | 核心工程图解 |
| :---: | :--- | :--- | :--- |
| **01** | [01-architecture-overview.md](./01-architecture-overview.md) | 整个项目 4 层代码怎么分层？每个文件管什么？ | 4 层内核分层全景图（零交叉布线）+ 3 条架构红线 |
| **02** | [02-loop-and-error-flow.md](./02-loop-and-error-flow.md) | 主循环怎么转？异常为什么分「软回传」和「硬熔断」？断点打在哪？ | 主循环三泳道工程流程图 + 异常分流决策树 + 3 轮 UML 时序图 |
| **03** | [03-dsh-design-patterns.md](./03-dsh-design-patterns.md) | 为什么要有 `project_messages` 投影插槽？和 DSH 的设计模式怎么一一对应？ | 账本/投影分离图 + 守卫管道对齐图 + 适配器与看门狗总览 |
| **附** | [v0.1-vs-dsh.md](./v0.1-vs-dsh.md) | `my-agent` v0.1 与 DSH 源码逐模块对照清单 | 源码文件级映射表 |

## 阅读与维护方式

- **GitHub 网页直接看（最省事）**：GitHub 原生高清渲染全部矢量 SVG，点击图片可放大无损查看细节，深色/浅色主题下均保持高对比度。
- **VS Code 本地看（零插件）**：打开任意 `docs/*.md` 按 `Ctrl+Shift+V`（macOS 为 `Cmd+Shift+V`）即可直接看图，无需安装额外 Mermaid 扩展。
- **边看图边按 `F5` 调试**：看完 `02` 里的断点地图后，直接在 VS Code 选「离线闭环演示（免 API Key）」按 `F5`，对照三泳道流程图与时序图走一遍 3 轮循环。
- **后续微步同步更新图表**：全部 SVG 均由纯标准库脚本 [scripts/generate_diagrams.py](./scripts/generate_diagrams.py) 生成，后续演进至 Step 02–12 时执行 `python3 docs/scripts/generate_diagrams.py` 即可一键重绘。
