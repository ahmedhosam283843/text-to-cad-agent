"""End-to-end graph tests with a scripted LLM (no Ollama needed)."""
import json

from cadagent.config import Settings
from cadagent.graph import run_spec
from cadagent.llm import ScriptedLLM
from conftest import REF

BRACKET = (REF / "bracket.py").read_text()
HAT = (REF / "hat_bracket.py").read_text()


def fence(code):
    return f"Here you go:\n```python\n{code}\n```\n"


def test_bracket_repairs_radius_bug(tmp_path, bracket_spec):
    """First attempt has the radius/diameter bug; the repair prompt carries the hint; the fix passes."""
    seen = []

    def responder(node, system, user):
        seen.append(node)
        if node == "parse_spec":
            return bracket_spec.model_dump()
        if node == "generate":
            return fence(BRACKET.replace("makeCylinder(d / 2,", "makeCylinder(d / 4,"))
        assert node == "repair" and "RADIUS" in user      # the hint reached the model
        return fence(BRACKET)

    s = Settings(runs_dir=tmp_path, auto=True, max_attempts=3)
    sm = run_spec("L-shaped bracket ...", "bracket", s, llm=ScriptedLLM(s, responder))
    assert sm["status"] == "success" and sm["attempts"] == 2 and not sm["pass_at_1"]
    assert seen == ["parse_spec", "generate", "repair"]
    run = next(tmp_path.iterdir())
    for f in ("final/model.step", "final/model.stl", "final/report.md", "events.jsonl", "checks.json",
              "attempt_01/report.json", "attempt_01/result.json", "attempt_01/code.py", "attempt_01/render.png"):
        assert (run / f).exists(), f
    for f in ("attempt_01/model.step", "attempt_02/model.stl"):   # models kept only in final/
        assert not (run / f).exists(), f


def _vague_then_clarified(hat_spec, calls):
    def responder(node, system, user):
        calls.append((node, user))
        if node == "parse_spec" and "Clarifications" not in user:
            return {"name": "sensor bracket", "completeness": 0.1,
                    "load": {"mass_kg": 1.0},
                    "missing_info": ["shape", "sensor footprint", "fastening", "stand-off"]}
        if node == "parse_spec":
            return hat_spec.model_dump()
        if node == "plan_assumptions":
            assert "t >= 3.0 mm" in user                   # engineering tool result reached the model
            return {"design_notes": "hat-shaped sheet bracket, stiffness-driven",
                    "questions": [{"question": "Sensor footprint?", "default_answer": "50 x 50 mm"},
                                  {"question": "Stand-off height?", "default_answer": "30 mm"}]}
        return fence(HAT)
    return responder


def test_vague_spec_asks_then_reparses(tmp_path, hat_spec):
    calls, asked = [], {}

    def answer(payload):
        asked.update(payload)
        return ["", "40 mm"]           # accept Q1's default, answer Q2 ourselves

    s = Settings(runs_dir=tmp_path, auto=False, max_attempts=2)
    sm = run_spec("A lightweight bracket ...", "sensor", s,
                  llm=ScriptedLLM(s, _vague_then_clarified(hat_spec, calls)), answer_fn=answer)
    assert len(asked["questions"]) == 2
    assert [n for n, _ in calls][:3] == ["parse_spec", "plan_assumptions", "parse_spec"]
    second_parse = calls[2][1]
    assert "A1: 50 x 50 mm (default)" in second_parse and "A2: 40 mm" in second_parse
    assert sm["status"] == "success", json.dumps(sm, indent=1)
    md = (next(tmp_path.iterdir()) / "assumptions.md").read_text(encoding="utf-8")
    assert "Engineering calculation" in md and "Final parameters" in md


def test_vague_spec_auto_uses_defaults(tmp_path, hat_spec):
    calls = []
    s = Settings(runs_dir=tmp_path, auto=True, max_attempts=2)
    sm = run_spec("A lightweight bracket ...", "sensor", s, llm=ScriptedLLM(s, _vague_then_clarified(hat_spec, calls)))
    assert sm["status"] == "success" and sm["clarified"]
    assert "A2: 30 mm (default)" in calls[2][1]


def test_load_sizing_raises_thin_wall(tmp_path, hat_spec):
    """An under-sized thickness from the clarified parse is raised by the deterministic engineering tool."""
    thin = hat_spec.model_copy(deep=True)
    thin.set_p("t", 1.5, "assumed")
    calls = []
    s = Settings(runs_dir=tmp_path, auto=True, max_attempts=1)
    run_spec("A lightweight bracket ...", "sensor", s, llm=ScriptedLLM(s, _vague_then_clarified(thin, calls)))
    gen_prompt = next(u for n, u in calls if n == "generate")
    assert "t = 3 mm (assumed)" in gen_prompt


def test_failure_cap_exports_partial(tmp_path, spacer_spec):
    def responder(node, system, user):
        if node == "parse_spec":
            return spacer_spec.model_dump()
        if node == "generate":
            return "```python\nimport cadquery as cq\nresult = cq.Workplane().boxx(1,1,1)\n```"
        return fence((REF / "wheel_spacer.py").read_text().replace('polarArray(p["pcd"] / 2,', 'polarArray(p["pcd"] / 2 + 3,'))

    s = Settings(runs_dir=tmp_path, auto=True, max_attempts=3)
    sm = run_spec("Wheel spacer ...", "spacer", s, llm=ScriptedLLM(s, responder))
    assert sm["status"] == "partial" and sm["attempts"] == 3
    hist = sm["attempt_history"]
    assert hist[0]["error_type"] == "contract" and hist[1]["error_type"] == "geometry"
    assert "pattern_2" in hist[1]["failed_checks"]
