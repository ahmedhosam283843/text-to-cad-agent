"""Central configuration. Everything can be overridden from the CLI or env vars."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PROMPTS_DIR = Path(__file__).resolve().parent / "prompts"

@dataclass
class Settings:
    model: str = os.getenv("CADAGENT_MODEL", "qwen2.5-coder:7b")          # writes the code
    # reads the spec (parse, clarifying questions): a general reasoning model reads shapes better than a coder.
    # "" = use `model` for everything.
    spec_model: str = os.getenv("CADAGENT_SPEC_MODEL", "qwen3:8b")
    # describes the iso view of a failed attempt in plain words, as a hint for repair, e.g. "gemma4:e2b".
    # "" = off. It never decides pass/fail: the measured checks do.
    vision_model: str = os.getenv("CADAGENT_VISION_MODEL", "")
    spec_think: bool = False       # qwen3 thinking mode: better reading, but much slower on a small GPU
    # reasoning of the code model: "" = model default; "true"/"false"; or a level "low"/"medium"/"high" for models
    # that cannot switch it off (gpt-oss). The spec model uses spec_think.
    think: str = os.getenv("CADAGENT_THINK", "")
    base_url: str = os.getenv("OLLAMA_HOST", "http://localhost:11434")
    num_ctx: int = int(os.getenv("CADAGENT_NUM_CTX", "8192"))
    keep_alive: str = "30m"
    seed: int = 0
    temp_parse: float = 0.0
    temp_codegen: float = 0.3
    max_attempts: int = 5
    max_clarify_rounds: int = 2     # ask -> re-parse -> still missing? ask again (once)
    exec_timeout_s: int = 60
    auto: bool = False              # skip the human-in-the-loop interrupt, take defaults
    runs_dir: Path = field(default_factory=lambda: ROOT / "runs")
