# learn-agentic（从 0 手写纯 Python AI 智能体）

不依赖任何重型 Agent 框架，用纯 Python 标准库从最小 40 行核心循环起步，按「一小步一个独立功能」逐层搭建自己的 AI 智能体。

- **Windows VS Code 开发目录**：`D:\code\learn-agentic`
- **Python 要求**：Python 3.12+（推荐用 `uv` 管理虚拟环境，运行期零第三方依赖）

---

## 一、Windows VS Code 3 步快速上手

1. **打开目录**：在 VS Code 中打开 `D:\code\learn-agentic`（建议安装官方 `Python` 扩展）。
2. **初始化虚拟环境与测试依赖**（只需首次执行，在 VS Code 终端运行）：
   ```powershell
   uv sync --extra dev
   ```
3. **直接按 `F5` 运行或单步断点调试**：已预置 `.vscode/launch.json` 调试配置：
   - **Step 01：前后对照演示（免 API Key）**：直观对比「单轮纯聊天 vs 40 行核心循环」
   - **Step 01：40 行核心循环单步调试（离线）**：推荐在 `steps/step01_minimal_loop.py` 的 `run_agent_loop` 处打断点，亲眼看 `messages` 账本逐轮增长
   - **Step 01：接入真实模型运行（读 `.env`）**：填入 DeepSeek / OpenAI 兼容接口即可真机实跑
   - **运行全部单元测试（pytest）**：验证核心循环与边界护栏

也可以直接在终端运行命令：

```powershell
# 1. 一键运行 Step 01 前后对照实测（免 API Key）
uv run python steps/step01_minimal_loop.py --mode compare

# 2. 运行全部单元测试（12 项）
uv run pytest -v

# 3. 接入真实模型（DeepSeek / OpenAI 兼容接口）
Copy-Item .env.example .env
# 编辑 .env，填入 AGENT_API_BASE / AGENT_API_KEY / AGENT_MODEL
uv run python steps/step01_minimal_loop.py --mode live --task "先列出工作区文件，读取 sample_note.md，然后把要点写入 step01_summary.md"
```

---

## 二、目录结构（教学单文件 + 工程化内核双视角）

```text
learn-agentic/
├── steps/
│   └── step01_minimal_loop.py   # Step 01 单文件白盒版（40 行核心循环，最适合逐行阅读与断点调试）
├── src/my_agent/                # 工程化模块内核（随每一步微步演进）
│   ├── loop.py                  # 核心循环（预留 project_messages 上下文投影接缝）
│   ├── types.py                 # 提供方无关的内部协议数据结构
│   ├── llm/                     # OpenAI 兼容直连适配器（防 302 泄密 + finish_reason 校验）+ 离线回放器
│   ├── tools/                   # 本地文件工具 + 联网搜索 + 统一工具调度入口
│   └── harness/                 # 安全护栏（路径沙盒/防覆写/三档预算看门狗）+ 黑匣子留痕
├── tests/                       # 离线回放与护栏单元测试（pytest）
├── workspace/                   # 沙盒工作区（所有文件读写只允许在此目录内）
├── runs/                        # 黑匣子轨迹目录（每次运行自动生成 messages.json / trace_meta.json / answer.md）
├── .vscode/                     # VS Code 预置解释器与 F5 调试配置
└── .env.example                 # 真实模型接口配置模板
```

---

## 三、微步演进路线

- **Step 01（当前）**：40 行最小核心循环（思考 → 调工具 → 回填账本 → 再决策）+ 黑匣子留痕
- **Step 02**：5 道基础安全护栏（路径沙盒、禁静默覆写、三档预算看门狗、防 302 泄密、异常脱敏）
- **Step 03**：4 级命令权限决策管线（`deny` → 越区人工确认 → `allow` → 兜底拦截）
- **Step 04–12**：文件指纹锁与原子写 → 中断自愈 → 三级 Skills 按需加载 → MCP 接入 → 账本与投影视图分离 → 超长输出落盘回读 → 6 段防孤儿压缩 → 插件 Hook 层 → 本地 RAG 与跨会话记忆
