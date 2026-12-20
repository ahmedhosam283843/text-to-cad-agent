from __future__ import annotations

import hashlib
import json
import re
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from ..config import PROMPTS_DIR, Settings
from ..llm import LLMClient
from ..schemas import Check, PartSpec


@dataclass
class Ctx:
    settings: Settings
    llm: LLMClient           # writes code (generate, repair)
    spec_llm: LLMClient      # reads the spec (parse, clarifying questions)
    vision_llm: Optional[LLMClient] = None   # looks at renders of failed attempts (critique); None = off


def load_prompt(name: str) -> str:
    return (PROMPTS_DIR / name).read_text(encoding="utf-8")


_FENCE = re.compile(r"```(?:python|py)?\s*\n(.*?)```", re.S)


def extract_code(text: str) -> str:
    blocks = _FENCE.findall(text or "")
    code = max(blocks, key=len) if blocks else (text or "")
    # strip CQ-editor helpers the model may have learned from GitHub
    code = "\n".join(l for l in code.splitlines() if not l.strip().startswith(("show_object(", "debug(")))
    return code.strip() + "\n"


def code_hash(code: str) -> str:
    norm = "\n".join(l.rstrip() for l in code.strip().splitlines() if l.strip() and not l.strip().startswith("#"))
    return hashlib.sha1(norm.encode()).hexdigest()[:12]


DROPPED = ("left out", "ignored")      # prefixes of the notes normalize_spec writes for values it drops


def spec_block(spec: PartSpec, checks: list[Check] | None = None) -> str:
    lines = [f"Part: {spec.name}"]
    if spec.description:
        lines.append(f"Shape: {spec.description}")
    lines.append("Parameters (use these exact PARAMS keys):")
    for p in spec.params:
        tag = "" if p.source == "spec" else " (assumed)"
        note = f"  # {p.note}" if p.note else ""
        lines.append(f"  - {p.name} = {p.value:g} {p.unit or ''}{tag}{note}")
    if spec.thickness_param:
        lines.append(f"Nominal wall/plate thickness: {spec.thickness_param}")
    if spec.envelopes:
        lines.append("Overall size: " + " or ".join(" x ".join(f"{x:g}" for x in e) for e in spec.envelopes) + " mm")
    if spec.holes:
        lines.append("Holes:")
        for h in spec.holes:
            pcd = f" on a {h.pcd:g} mm circle" if h.pcd else ""
            lines.append(f"  - {h.count} x diameter {h.diameter:g} mm, {h.location or 'location unspecified'}, "
                         f"pattern {h.pattern}{pcd}, {'through' if h.through else 'blind'}")
    if spec.material:
        lines.append(f"Material: {spec.material}")
    if spec.mass_budget_g:
        lines.append(f"Mass budget: {spec.mass_budget_g:g} g")
    if spec.load:
        ld = spec.load
        lines.append(f"Load: carries {ld.mass_kg:g} kg at {ld.g_load:g} g"
                     + (f", lever arm {ld.arm_mm:g} mm" if ld.arm_mm else "")
                     + (f", load-carrying width {ld.section_width_mm:g} mm" if ld.section_width_mm else ""))
    design = [a for a in spec.assumptions if not a.startswith(DROPPED)]     # notes on dropped values: report only
    if design:
        lines.append("Design assumptions:")
        lines += [f"  - {a}" for a in design]
    if checks:
        lines.append("The result will be measured automatically against:")
        lines += [f"  - {c.description}" for c in checks]
    return "\n".join(lines)


def attempt_dir(run_dir: str, attempt: int) -> Path:
    """One folder per attempt (code.py, render.png, checks.md) so the progress is easy to follow."""
    d = Path(run_dir) / f"attempt_{attempt:02d}"
    d.mkdir(parents=True, exist_ok=True)
    return d


def write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if hasattr(obj, "model_dump"):
        obj = obj.model_dump()
    path.write_text(json.dumps(obj, indent=2, default=str), encoding="utf-8")


def log_event(run_dir: str, node: str, **data) -> None:
    rec = {"ts": round(time.time(), 3), "node": node}
    for k, v in data.items():
        rec[k] = v.model_dump() if hasattr(v, "model_dump") else v
    with open(Path(run_dir) / "log.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, default=str) + "\n")
