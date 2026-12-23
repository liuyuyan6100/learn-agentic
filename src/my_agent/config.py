"""Runtime configuration loader (environment + optional .env file)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from my_agent.types import BudgetLimits


def load_dotenv(env_path: Path) -> None:
    """Minimal .env loader using stdlib only; never overwrites existing env vars."""
    if not env_path.is_file():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


@dataclass(frozen=True, slots=True)
class AgentConfig:
    api_base: str
    api_key: str
    model: str
    workspace: Path
    runs_dir: Path
    budget: BudgetLimits
    tavily_api_key: str = ""
    http_timeout_sec: int = 60

    @classmethod
    def from_env(cls, root_dir: Path | None = None) -> "AgentConfig":
        base_dir = (root_dir or Path.cwd()).resolve()
        load_dotenv(base_dir / ".env")

        workspace_raw = os.environ.get("AGENT_WORKSPACE", "./workspace")
        workspace = Path(workspace_raw)
        if not workspace.is_absolute():
            workspace = (base_dir / workspace).resolve()
        else:
            workspace = workspace.resolve()

        runs_raw = os.environ.get("AGENT_RUNS_DIR", "./runs")
        runs_dir = Path(runs_raw)
        if not runs_dir.is_absolute():
            runs_dir = (base_dir / runs_dir).resolve()
        else:
            runs_dir = runs_dir.resolve()

        return cls(
            api_base=os.environ.get("AGENT_API_BASE", "https://api.deepseek.com/v1").rstrip("/"),
            api_key=os.environ.get("AGENT_API_KEY", ""),
            model=os.environ.get("AGENT_MODEL", "deepseek-chat"),
            workspace=workspace,
            runs_dir=runs_dir,
            tavily_api_key=os.environ.get("TAVILY_API_KEY", ""),
            http_timeout_sec=int(os.environ.get("AGENT_HTTP_TIMEOUT_SEC", "60")),
            budget=BudgetLimits(
                max_model_calls=int(os.environ.get("AGENT_MAX_MODEL_CALLS", "6")),
                max_tool_calls=int(os.environ.get("AGENT_MAX_TOOL_CALLS", "8")),
                max_search_calls=int(os.environ.get("AGENT_MAX_SEARCH_CALLS", "4")),
            ),
        )
