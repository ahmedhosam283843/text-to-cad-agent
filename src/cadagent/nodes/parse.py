"""parse_spec: written spec (+ clarification answers) -> PartSpec (LLM, JSON-schema constrained),
then deterministic, part-agnostic clean-up and engineering sizing."""
from __future__ import annotations

import re
from pathlib import Path

from .. import engineering
from ..schemas import PartSpec
from .common import Ctx, load_prompt, log_event, write_json


def _snake(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_") or "p"


def normalize_spec(spec: PartSpec) -> PartSpec:
    seen, params = set(), []
    for p in spec.params:
        p.name = _snake(p.name)
        if p.name not in seen:
            seen.add(p.name)
            params.append(p)
    spec.params = params
    if spec.thickness_param:
        spec.thickness_param = _snake(spec.thickness_param)
        if spec.thickness_param not in seen:
            spec.thickness_param = None
    spec.envelopes = [sorted(e, reverse=True) for e in spec.envelopes if len(e) == 3 and all(x > 0 for x in e)]
    spec.holes = [h for h in spec.holes if h.count > 0 and h.diameter > 0]
    return spec


def apply_load_sizing(spec: PartSpec) -> None:
    """If the part carries a load, make sure the wall thickness meets stiffness and strength."""
    ld = spec.load
    if not (ld and ld.arm_mm and ld.section_width_mm and spec.thickness_param):
        return
    sizing = engineering.size_thickness(ld.mass_kg, ld.arm_mm, ld.section_width_mm,
                                        material=engineering.material_key(spec.material), g_load=ld.g_load)
    c = sizing["chosen"]
    if (spec.thickness or 0) < c["t_mm"]:
        spec.set_p(spec.thickness_param, c["t_mm"], "assumed", "engineering sizing")
        spec.assumptions.append(f"{spec.thickness_param} raised to {c['t_mm']} mm by the engineering check "
                                f"(f1 {c['f1_Hz']} Hz, SF {c['safety_factor']})")


def needs_assumptions(spec: PartSpec) -> bool:
    return bool(spec.missing_info) or spec.completeness < 0.5 or not spec.params


def parse_spec(state: dict, ctx: Ctx) -> dict:
    system = load_prompt("parse_spec.md")
    text = state["spec_text"]
    if state.get("clarified"):
        text += "\n\nClarifications (answers to the engineering questions):\n" + state.get("clarifications", "")
    usage, last_err = [], None
    for attempt in range(2):
        try:
            spec, u = ctx.llm.structured("parse_spec", system, text, PartSpec, temperature=ctx.settings.temp_parse)
            usage.append(u)
            break
        except Exception as e:  # noqa: BLE001
            last_err = e
            log_event(state["run_dir"], "parse_spec", error=str(e), retry=attempt)
    else:
        raise RuntimeError(f"spec parsing failed twice: {last_err}")
    raw = spec.model_copy(deep=True)
    spec = normalize_spec(spec)
    if state.get("clarified"):
        apply_load_sizing(spec)
    name = "parsed_spec_clarified.json" if state.get("clarified") else "parsed_spec.json"
    write_json(Path(state["run_dir"]) / name, {"input": text, "raw_llm": raw.model_dump(), "normalized": spec.model_dump()})
    log_event(state["run_dir"], "parse_spec", spec=spec, usage=usage[-1], clarified=bool(state.get("clarified")))
    return {"spec": spec, "usage": usage}


def route_after_parse(state: dict) -> str:
    if state.get("clarified") or not needs_assumptions(state["spec"]):
        return "derive_checks"
    return "plan_assumptions"
