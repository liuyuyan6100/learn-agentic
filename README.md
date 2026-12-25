# learn-agentic（从 0 手写纯 Python DeepSeek 智能体）

不依赖任何重型 Agent 框架，用纯 Python 标准库从最小核心循环起步，直连 DeepSeek / OpenAI 兼容接口，按「一小步一个独立功能」持续演进一套**教学与实战合一**的 AI 智能体内核。

- **单一代码主干 + Git Tag 演进**：全仓库只维护唯一一套 `src/my_agent/` 代码，不再拆分“教学版 / 工程版”两套实现；每完成一个微步功能即打一个 Git Tag（如 `step-01`、`step-02`），用 `git diff` 直观对照每一步新增了哪些能力。
- **运行期零第三方依赖**：标准库直接实现核心循环、文件工具、安全护栏与 HTTP 接口调用。
- **Python 要求**：Python 3.12+。

---

## 一、PC 快速克隆与安装测试（Windows / macOS 通用）

### 1. 克隆代码

```powershell
git clone https://github.com/liuyuyan6100/learn-agentic.git
cd learn-agentic
```

### 2. 安装开发环境并跑通测试

**方式 A：使用 `uv`（推荐）**
```powershell
uv sync --extra dev
uv run pytest -v
uv run my-agent --offline-demo
```

**方式 B：使用标准 `venv + pip`（未装 `uv` 时）**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
pytest -v
python -m my_agent.cli --offline-demo
```

### 3. 三种运行方式（全部走同一套 `src/my_agent/` 内核）

```powershell
# 1) 免 API Key：3 轮离线闭环演示（观察黑匣子 messages.json 与 trace_meta.json 里的 budget）
python -m my_agent.cli --offline-demo

# 2) 免 API Key：前后对照演示（单轮纯聊天 vs my_agent 核心循环）
python -m my_agent.cli --compare

# 3) 接入 DeepSeek 真实模型实战运行
Copy-Item .env.example .env
# 编辑 .env，填入 AGENT_API_KEY（默认已配置 DeepSeek 接口 https://api.deepseek.com/v1 与 deepseek-chat）
python -m my_agent.cli --task "先列出工作区文件，读取 sample_note.md，总结核心原则并写入 summary.md"
```

### 4. VS Code 一键断点调试（`F5`）

在 VS Code 中打开项目根目录（建议安装官方 `Python` 扩展），已预置 `.vscode/launch.json` 调试配置，直接按 `F5` 选择：
- **离线闭环演示（免 API Key）**：推荐在 `src/my_agent/loop.py` 的 `run_agent_loop` 处打断点，观察 `ledger` 账本逐轮增长与 `budget` 统计
- **前后对照演示：纯聊天 vs 智能体（免 API Key）**：直观对比单轮聊天与核心循环的差异
- **接入真实模型运行（读 `.env`）**：填入 DeepSeek / OpenAI 兼容接口即可真机实跑并记录黑匣子
- **运行全部单元测试（pytest）**：一键验证核心循环、CLI 与安全护栏测试

---

## 二、目录结构（教学与实战统一的唯一主干）

```text
learn-agentic/
├── src/my_agent/                # 唯一核心源码（教学演示与实战运行完全共用）
│   ├── cli.py                   # 统一命令行入口（--offline-demo / --compare / --task）
│   ├── config.py                # 零依赖 .env 与运行配置加载
│   ├── loop.py                  # ~40 行白盒核心循环（预留 project_messages 上下文投影接缝）
│   ├── types.py                 # 提供方无关的内部协议数据结构
│   ├── llm/                     # OpenAI 兼容直连适配器（防 302 泄密 + finish_reason 校验）+ 离线回放器
│   ├── tools/                   # 本地文件工具 + 联网搜索 + 统一工具调度入口
│   └── harness/                 # 安全护栏（路径沙盒/防覆写/三档预算看门狗）+ 黑匣子留痕（含 budget）
├── tests/                       # 核心循环、CLI 与安全护栏单元测试（pytest）
├── docs/                        # 图解架构/流程图文档（见 docs/README.md：01 架构总图 / 02 循环与异常分流 / 03 DSH 设计模式）
├── workspace/                   # 沙盒工作区（所有文件读写只允许在此目录内）
├── runs/                        # 统一黑匣子轨迹目录（每次运行自动生成 messages.json / trace_meta.json / answer.md）
├── .vscode/                     # VS Code 预置解释器与 F5 调试配置
└── .env.example                 # 真实模型接口配置模板
```

---

## 三、按 Git Tag 查看每一步微步演进

每完成一个小功能，仓库会在 `main` 分支上打对应标签（`step-01`、`step-02` ...），方便随时回看或对比每一步的增量代码：

```powershell
# 查看全部已发布的步骤标签
git tag -l

# 切换到某一步查看当时最精简的代码状态
git checkout step-01

# 查看任意两步之间的精确代码变化（待 step-02 发布后可用）
git diff step-01..step-02 -- src/
```

### 微步演进路线

- **Step 01（`step-01` · 当前）**：最小核心循环（思考 → 调工具 → 回填账本 → 再决策）+ 4 层代码框架 + 5 道基础安全护栏与统一黑匣子（含 `budget` 统计）
- **Step 02**：5 道安全护栏专题对照实测与防线演进（路径沙盒、禁静默覆写、三档预算看门狗、防 302 泄密、异常脱敏）
- **Step 03**：4 级命令权限决策管线（`deny` → 越区人工确认 → `allow` → 兜底拦截）
- **Step 04–12**：文件指纹锁与原子写 → 中断自愈 → 三级 Skills 按需加载 → MCP 接入 → 账本与投影视图分离 → 超长输出落盘回读 → 6 段防孤儿压缩 → 插件 Hook 层 → 本地 RAG 与跨会话记忆
