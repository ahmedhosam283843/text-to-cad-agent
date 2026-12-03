"""The spec-understanding half of the graph: parse_spec -> (plan_assumptions -> ask_human -> parse_spec)*.

parse_spec turns the written spec (+ clarification answers) into a PartSpec (LLM, JSON-schema constrained), then
applies deterministic, part-agnostic clean-up and engineering sizing.

If the parse is incomplete, ALL missing values are asked in ONE round: a numbered list of open items, each with a
proposed default. The user answers once, in free text (or accepts every default). The round is appended to the
spec text as a "Clarifications" section and the spec is parsed again; if something is still missing, a second,
shorter round asks only for that (up to Settings.max_clarify_rounds)."""
from __future__ import annotations

import re

from langgraph.types import interrupt

from .. import engineering
from ..checks import MIN_LIGAMENT
from ..schemas import AssumptionPlan, Param, PartSpec, Question
from .common import Ctx, load_prompt, log_event, spec_block


def _snake(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_") or "p"


_WORDS = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve".split())}
MISREAD = "which is not in the text"     # marks a param the parse calls stated (source "spec") that the text lacks


_UNIT_MM = {"cm": 10, "m": 1000, "in": 25.4, "inch": 25.4, "inches": 25.4}   # any other number counts as mm


def _numbers(text: str) -> tuple[set[float], set[float], set[float]]:
    """Numbers of the text: (lengths in mm, masses in g, numbers written as words up to twelve).
    A conversion applies only to a number written with that unit ("12 cm" -> 120 mm, "1 kg" -> 1000 g)."""
    lengths, masses = set(), set()
    for x, unit in re.findall(r"(\d+(?:[.,]\d+)?)\s*([a-z]*)", text.lower()):
        v = float(x.replace(",", "."))
        if unit in ("kg", "g"):
            masses.add(v * (1000 if unit == "kg" else 1))
        else:
            lengths.add(v * _UNIT_MM.get(unit, 1))
    return lengths, masses, {float(_WORDS[w]) for w in re.findall(r"[a-z]+", text.lower()) if w in _WORDS}


def _near(v: float, cands) -> bool:
    return any(abs(v - c) <= 0.01 + 0.005 * abs(c) for c in cands)


def _traceable(v: float, nums: tuple[set[float], set[float], set[float]]) -> bool:
    """v is a length of the text, half of one (a radius), or the sum of two different ones (an overall size).
    Number words ("two holes") count only as themselves."""
    lengths, _, words = nums
    ls = sorted(lengths)
    return _near(v, words | lengths | {n / 2 for n in ls} | {a + b for i, a in enumerate(ls) for b in ls[i + 1:]})


def normalize_spec(spec: PartSpec, text: str, final: bool = False) -> PartSpec:
    """Deterministic, part-agnostic clean-up of the LLM's parse, plus one rule against invented data:

    every number the agent builds or checks against must be traceable to `text` (the spec, plus the clarification
    answers once there are any). While a question round is left, an untraceable value becomes an open item; in the
    `final` parse it is left out. A material, mass budget or carried mass that the text does not contain is dropped."""
    seen, params = set(), []
    for p in spec.params:
        p.name = _snake(p.name)
        if p.name not in seen:
            seen.add(p.name)
            params.append(p)
    spec.envelopes = [sorted(e, reverse=True) for e in spec.envelopes if len(e) == 3 and all(x > 0 for x in e)]
    spec.holes = [h for h in spec.holes if h.count > 0 and h.diameter > 0]
    if spec.load and spec.load.mass_kg <= 0:
        spec.load = None

    nums, low = _numbers(text), text.lower()

    def keep(what: str, v: float, why: str) -> bool:
        """Record an untraceable value: an open item while a round is left (kept for now), else left out."""
        if final:
            spec.assumptions.append(f"left out {what} = {v:g}: not in the text or the answers")
            return False
        spec.missing_info.append(f"{what} ({why})")
        return True

    def stated(p) -> bool:                  # a mass param (kg, g) is looked up among the masses, others among lengths
        unit = (p.unit or "").lower()
        if unit in ("kg", "g"):
            return _near(p.value * (1000 if unit == "kg" else 1), nums[1])
        return _traceable(p.value, nums)

    spec.params = [p for p in params if stated(p) or keep(
        p.name, p.value, f"the parser read {p.value:g} {p.unit}, {MISREAD}" if p.source == "spec"
        else f"not stated; the parser guessed {p.value:g} {p.unit}")]
    if spec.thickness_param and _snake(spec.thickness_param) in {p.name for p in spec.params}:
        spec.thickness_param = _snake(spec.thickness_param)
    else:
        spec.thickness_param = None
    spec.holes = [h for h in spec.holes if _traceable(h.diameter, nums) or keep(
        f"diameter of the {h.count} holes ({h.location or 'location unspecified'})", h.diameter,
        f"not stated; the parser guessed {h.diameter:g} mm")]
    if spec.material and not any(w in low for w in re.findall(r"[a-z0-9]{3,}", spec.material.lower())):
        spec.assumptions.append(f"ignored material '{spec.material}': not in the text")
        spec.material = None
    if spec.mass_budget_g and not _near(spec.mass_budget_g, nums[1]):     # masses must be written with g or kg
        spec.assumptions.append(f"ignored mass budget {spec.mass_budget_g:g} g: not in the text")
        spec.mass_budget_g = None
    if spec.load and not _near(spec.load.mass_kg * 1000, nums[1]):
        spec.assumptions.append(f"ignored load of {spec.load.mass_kg:g} kg: not in the text")
        spec.load = None

    # an overall size must follow from the dimensions (a value or the sum of two), else it is a guess
    vals = [p.value for p in spec.params if p.value > 0]
    implied = vals + [a + b for i, a in enumerate(vals) for b in vals[i:]]
    dropped = [e for e in spec.envelopes if not all(any(abs(x - v) <= 0.5 for v in implied) for x in e)]
    if dropped:
        spec.envelopes = [e for e in spec.envelopes if e not in dropped]
        spec.assumptions.append(f"ignored overall size(s) {dropped}: not implied by the stated dimensions")
    # a hole circle must be stated and must fit inside the part; an unknown one is asked for
    size = max((max(e) for e in spec.envelopes), default=0.0)
    for h in spec.holes:
        circle = f"diameter of the circle the {h.count} x {h.diameter:g} mm holes sit on"
        if h.pcd and size and h.pcd + h.diameter + 2 * MIN_LIGAMENT > size + 0.5:
            keep(circle, h.pcd, f"the parser read {h.pcd:g} mm, which does not fit inside the {size:g} mm part "
                                f"with {MIN_LIGAMENT:g} mm of material around the holes")
            h.pcd = None
        elif h.pcd and not _traceable(h.pcd, nums):
            keep(circle, h.pcd, f"not stated; the parser guessed {h.pcd:g} mm")
            h.pcd = None
        elif h.pattern == "circular" and h.count >= 3 and not h.pcd and not final:
            spec.missing_info.append(circle)
    return spec


def apply_load_sizing(spec: PartSpec) -> None:
    """If the part carries a load, make sure the wall thickness meets stiffness and strength."""
    ld = spec.load
    if not (ld and ld.arm_mm and ld.section_width_mm):
        return
    sizing = engineering.size_thickness(ld.mass_kg, ld.arm_mm, ld.section_width_mm,
                                        material=engineering.material_key(spec.material), g_load=ld.g_load)
    c = sizing["chosen"]
    if not spec.thickness_param:            # still no thickness after clarification: size one
        spec.params.append(Param(name="wall_thickness", value=c["t_mm"], source="assumed",
                                 note="engineering sizing; no thickness was given"))
        spec.thickness_param = "wall_thickness"
        spec.assumptions.append(f"wall_thickness = {c['t_mm']} mm from the engineering check "
                                f"(f1 {c['f1_Hz']} Hz, SF {c['safety_factor']})")
        return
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
        text += ("\n\nClarifications (open items, proposed defaults and the customer's answers):\n"
                 + state.get("clarifications", "")
                 + "\nUse the customer's answers where they apply and the proposed defaults for every other item.")
    usage, last_err = [], None
    for attempt in range(2):
        try:
            spec, u = ctx.spec_llm.structured("parse_spec", system, text, PartSpec, temperature=ctx.settings.temp_parse)
            usage.append(u)
            break
        except Exception as e:  # noqa: BLE001
            last_err = e
            log_event(state["run_dir"], "parse_spec", error=str(e), retry=attempt)
    else:
        raise RuntimeError(f"spec parsing failed twice: {last_err}")
    raw = spec.model_copy(deep=True)
    # numbers may come from the spec and from answers / accepted defaults, not from the question wording
    answers = " ".join(re.findall(r"(?:proposed default|Customer's answer): (.*)", state.get("clarifications", "")))
    final = state.get("rounds", 0) >= state.get("max_rounds", 2)        # no question round left
    spec = normalize_spec(spec, state["spec_text"] + "\n" + answers, final=final)
    if state.get("clarified"):                  # after the questions the engineering tool sizes the wall
        apply_load_sizing(spec)
    elif spec.load and not spec.thickness_param:
        spec.missing_info.append("wall thickness of the load-carrying section")
    log_event(state["run_dir"], "parse_spec", clarified=bool(state.get("clarified")), input=text, raw_llm=raw,
              spec=spec, usage=usage[-1])
    return {"spec": spec, "usage": usage}


def route_after_parse(state: dict) -> str:
    """Ask (again) while something is still missing, up to max_rounds rounds; then go on with what we have."""
    if needs_assumptions(state["spec"]) and state.get("rounds", 0) < state.get("max_rounds", 2):
        return "plan_assumptions"
    return "derive_checks"


# ------------------------------------------------------------------ clarification round
MAX_ITEMS = 10


LEAVE_OUT = "leave this value out: the text does not state another value"


def plan_assumptions(state: dict, ctx: Ctx) -> dict:
    """One question per open item, decided here (the model cannot add or drop items); the model only proposes a
    default for each. A default that replaces a misread value must itself be a number of the spec text."""
    spec: PartSpec = state["spec"]
    items = list(dict.fromkeys(spec.missing_info))[:MAX_ITEMS] or ["the overall shape and every main dimension"]
    eng_txt = engineering.sizing_grid(spec.load.mass_kg, spec.material, spec.load.g_load) if spec.load else ""
    user = (f"Original spec:\n{state['spec_text']}\n\nParsed so far:\n{spec_block(spec)}\n\n"
            "Open items (one default each, in this order):\n"
            + "\n".join(f"{i}. {m}" for i, m in enumerate(items, 1)) + f"\n\n{eng_txt}")
    if state.get("clarifications"):
        user += f"\n\nAlready answered:\n{state['clarifications']}"
    got, usage = ctx.spec_llm.structured("plan_assumptions", load_prompt("plan_assumptions.md"), user,
                                         AssumptionPlan, temperature=ctx.settings.temp_parse)
    stated = _numbers(state["spec_text"])
    questions = []
    for i, item in enumerate(items):
        q = got.questions[i] if i < len(got.questions) else Question(question=item, default_answer=_default_for(item))
        d = q.default_answer
        if MISREAD in item:
            n = re.search(r"\d+(?:[.,]\d+)?", d)
            d = d if n and _traceable(float(n.group().replace(",", ".")), stated) else LEAVE_OUT
        questions.append(Question(question=item, default_answer=d, rationale=q.rationale))
    plan = AssumptionPlan(questions=questions)
    log_event(state["run_dir"], "plan_assumptions", round=state.get("rounds", 0) + 1, plan=plan,
              engineering=eng_txt, usage=usage)
    return {"plan": plan, "usage": [usage]}


def _default_for(item: str) -> str:
    """Default when the model gave none: the parser's own guess if it made one, else a standard choice."""
    m = re.search(r"guessed ([\d.]+ ?\w*)", item)
    return m.group(1) if m else "a standard engineering value consistent with the other dimensions"


def ask_human(state: dict, ctx: Ctx) -> dict:
    """Show all open items at once and pause for ONE free-text answer. No LLM call here: this node re-runs
    from the top on resume."""
    plan: AssumptionPlan = state["plan"]
    rnd = state.get("rounds", 0) + 1
    if state.get("auto"):
        answer = ""
    else:
        reply = interrupt({"round": rnd, "items": [q.model_dump() for q in plan.questions],
                           "how_to_answer": "one free-text answer covering any items; empty = accept all defaults"})
        answer = ((reply or {}).get("answer") or "").strip() if isinstance(reply, dict) else ""
    items = "\n".join(f"  {i}. {q.question} -> proposed default: {q.default_answer}"
                      for i, q in enumerate(plan.questions, 1))
    block = (f"Round {rnd}, open items:\n{items}\n"
             f"Customer's answer: {answer or '(none: accept all proposed defaults)'}")
    text = (state.get("clarifications", "") + "\n\n" + block).strip()
    log_event(state["run_dir"], "ask_human", round=rnd, auto=bool(state.get("auto")), answer=answer)
    return {"clarifications": text, "clarified": True, "rounds": rnd}
