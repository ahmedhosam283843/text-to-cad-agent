"""Central configuration. Everything can be overridden from the CLI or env vars."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROMPTS_DIR = Path(__file__).resolve().parent / "prompts"


@dataclass
class Settings:
    provider: str = os.getenv("CADAGENT_PROVIDER", "ollama")
    model: str = os.getenv("CADAGENT_MODEL", "qwen2.5-coder:7b")
    base_url: str = os.getenv("OLLAMA_HOST", "http://localhost:11434")
    num_ctx: int = int(os.getenv("CADAGENT_NUM_CTX", "8192"))
    keep_alive: str = "30m"
    seed: int = 0
    temp_parse: float = 0.0
    temp_codegen: float = 0.3
    temp_bump: float = 0.3          # added when the model repeats identical code
    max_attempts: int = 5
    exec_timeout_s: int = 60
    auto: bool = False              # skip the human-in-the-loop interrupt, take defaults
    runs_dir: Path = field(default_factory=lambda: ROOT / "runs")
