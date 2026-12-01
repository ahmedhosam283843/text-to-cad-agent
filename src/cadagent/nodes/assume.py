"""plan_assumptions (LLM + engineering tool) and ask_human (LangGraph interrupt).

The answers (the user's, or the LLM's default answers in --auto mode) are appended to the
spec text as a "Clarifications" section, and the graph goes back to parse_spec."""
from __future__ import annotations

from pathlib import Path

from langgraph.types import interrupt

from .. import engineering
from ..schemas import AssumptionPlan, PartSpec
from .common import Ctx, load_prompt, log_event, spec_block


def plan_assumptions(state: dict, ctx: Ctx) -> dict:
    spec: PartSpec = state["spec"]
    eng_txt = ""
    if spec.load:
        eng_txt = engineering.sizing_grid(spec.load.mass_kg, spec.material, spec.load.g_load)
    user = (f"Original spec:\n{state['spec_text']}\n\nParsed so far:\n{spec_block(spec)}\n\n"
            f"Missing information: {', '.join(spec.missing_info) or 'none listed'}\n\n{eng_txt}")
    plan, usage = ctx.llm.structured("plan_assumptions", load_prompt("plan_assumptions.md"), user, AssumptionPlan,
                                     temperature=ctx.settings.temp_parse)
    lines = ["# Clarifying questions", "", "| # | Question | Default answer | Rationale |", "|---|---|---|---|"]
    lines += [f"| {i} | {q.question} | {q.default_answer} | {q.rationale} |" for i, q in enumerate(plan.questions, 1)]
    if plan.design_notes:
        lines += ["", "## Design notes (LLM)", "", plan.design_notes]
    if eng_txt:
        lines += ["", "## Engineering calculation (deterministic tool)", "", "```", eng_txt, "```"]
    (Path(state["run_dir"]) / "assumptions.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    log_event(state["run_dir"], "plan_assumptions", plan=plan, usage=usage)
    return {"plan": plan, "usage": [usage]}


def ask_human(state: dict, ctx: Ctx) -> dict:
    """Pause for the user. No LLM call here: this node re-runs from the top on resume."""
    plan: AssumptionPlan = state["plan"]
    if state.get("auto"):
        answers = []
    else:
        reply = interrupt({"questions": [q.model_dump() for q in plan.questions],
                           "how_to_answer": "list of answers in question order; empty string = accept the default"})
        answers = (reply or {}).get("answers", []) if isinstance(reply, dict) else []
    qa = []
    for i, q in enumerate(plan.questions):
        given = answers[i].strip() if i < len(answers) and answers[i] else ""
        qa.append(f"Q{i+1}: {q.question}\nA{i+1}: {given or q.default_answer}" + ("" if given else " (default)"))
    text = "\n".join(qa)
    with open(Path(state["run_dir"]) / "assumptions.md", "a", encoding="utf-8") as f:
        f.write(f"\n## Answers used{' (auto mode: defaults)' if state.get('auto') else ''}\n\n```\n{text}\n```\n")
    log_event(state["run_dir"], "ask_human", auto=bool(state.get("auto")), answers=answers)
    return {"clarifications": text, "clarified": True}
