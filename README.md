# learn-agentic（从 0 手写纯 Python DeepSeek 智能体）

不依赖任何重型 Agent 框架，用纯 Python 标准库从最小 40 行核心循环起步，直连 DeepSeek / OpenAI 兼容接口，按「一小步一个独立功能」逐层搭建自己的 AI 智能体。

- **运行期零第三方依赖**：标准库直接实现核心循环、文件工具与 HTTP 接口调用
- **Python 要求**：Python 3.12+（单文件 `steps/step01_minimal_loop.py` 甚至在 Python 3.9+ 下即可零依赖直接运行）

---

## 一、PC 快速克隆与安装测试（Windows / macOS 通用）

### 1. 克隆代码

```powershell
git clone https://github.com/liuyuyan6100/learn-agentic.git
cd learn-agentic
```

### 2. 方式 A：零依赖直接试跑（无需装任何包）

```powershell
# 1) 免 API Key 跑前后对照演示（普通单轮聊天 vs 40 行核心循环）
python steps/step01_minimal_loop.py --mode compare

# 2) 接入 DeepSeek 真实模型跑一次文件读写闭环
Copy-Item .env.example .env
# 编辑 .env，填入 AGENT_API_KEY（默认已配置 DeepSeek 接口 https://api.deepseek.com/v1 与 deepseek-chat）
python steps/step01_minimal_loop.py --mode live --task "先列出工作区文件，读取 sample_note.md，然后把要点写入 step01_summary.md"
```

### 3. 方式 B：完整安装与单元测试（推荐开发调试）

**使用 `uv`（推荐）**：
```powershell
uv sync --extra dev
uv run pytest -v
uv run python steps/step01_minimal_loop.py --mode compare
```

**或使用标准 `venv + pip`（未装 `uv` 时）**：
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
pytest -v
```

### 4. VS Code 一键断点调试（`F5`）

在 VS Code 中打开项目根目录（建议安装官方 `Python` 扩展），已预置 `.vscode/launch.json` 调试配置，直接按 `F5` 选择：
- **Step 01：前后对照演示（免 API Key）**：直观对比「单轮纯聊天 vs 40 行核心循环」
- **Step 01：40 行核心循环单步调试（离线）**：推荐在 `steps/step01_minimal_loop.py` 的 `run_agent_loop` 处打断点，观察 `messages` 账本逐轮增长
- **Step 01：接入真实模型运行（读 `.env`）**：填入 DeepSeek / OpenAI 兼容接口即可真机实跑
- **模块化内核：离线闭环演示（my-agent）**：运行工程化 4 层代码框架
- **运行全部单元测试（pytest）**：一键验证 12 项核心循环与边界护栏测试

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
