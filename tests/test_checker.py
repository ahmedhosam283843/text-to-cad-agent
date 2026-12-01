"""Test the verifier before trusting it with the agent:
reference models must pass every check; deliberately broken mutants must fail
the *right* check."""
import pytest

from cadagent.checks import derive_checks, run_checks
from cadagent.geometry.runner import run
from conftest import REF


def _evaluate(code: str, spec, tmp_path):
    f = tmp_path / "code.py"
    f.write_text(code, encoding="utf-8")
    res = run(f, tmp_path / "out", spec.thickness_param)
    assert res["ok"], res
    return run_checks(derive_checks(spec), res["metrics"]), res["metrics"]


@pytest.mark.parametrize("ref, fixture", [("bracket.py", "bracket_spec"), ("wheel_spacer.py", "spacer_spec"),
                                          ("hat_bracket.py", "hat_spec")])
def test_reference_passes(ref, fixture, tmp_path, request):
    spec = request.getfixturevalue(fixture)
    rep, m = _evaluate((REF / ref).read_text(), spec, tmp_path)
    assert rep.passed, rep.table()
    assert all(r.passed for r in rep.results), rep.table()


BRACKET_MUTANTS = {
    # name: (old, new, check that must fail)
    "radius_for_diameter": ('makeCylinder(d / 2,', 'makeCylinder(d / 4,', "holes"),
    "hole_missing": ("# holes in vertical leg, drilled along X\n",
                     "# holes in vertical leg\n        if i == 2:\n            continue\n", "holes"),
    "hole_breaks_edge": ("cq.Vector(x, yc, -1)", "cq.Vector(x, bb.ymin + 1, -1)", "through"),
    "hardcoded_not_parametric": ('a, b, w, t, d = p["leg_a"], p["leg_b"], p["width"], p["t"], p["hole_d"]',
                                 'a, b, w, t, d = 80.0, 40.0, 40.0, 5.0, 6.0', "parametric"),
    "thin_plate": ('"t": 5.0', '"t": 3.0', "thickness"),
}


@pytest.mark.parametrize("name", list(BRACKET_MUTANTS))
def test_bracket_mutants_fail(name, bracket_spec, tmp_path):
    old, new, must_fail = BRACKET_MUTANTS[name]
    src = (REF / "bracket.py").read_text()
    assert old in src
    rep, _ = _evaluate(src.replace(old, new), bracket_spec, tmp_path)
    failed = {r.id for r in rep.failed()}
    assert must_fail in failed, rep.table()
    assert not rep.passed


def test_bracket_two_separate_solids(bracket_spec, tmp_path):
    code = """
import cadquery as cq
PARAMS = {"leg_a": 80.0, "leg_b": 40.0, "width": 40.0, "t": 5.0}
def build(p=PARAMS):
    a = cq.Workplane("XY").box(p["leg_a"], p["width"], p["t"], centered=False)
    b = cq.Workplane("XY").box(p["t"], p["width"], p["leg_b"], centered=False).translate((-p["t"] - 0.5, 0, 0))
    return a.add(b)
result = build()
"""
    rep, m = _evaluate(code, bracket_spec, tmp_path)
    assert m["n_solids"] == 2
    assert "valid_solid" in {r.id for r in rep.failed()}


SPACER_MUTANTS = {
    "wrong_pcd": ('polarArray(p["pcd"] / 2,', 'polarArray(p["pcd"] / 2 + 5,', "pattern_2"),
    "pcd_as_radius": ('polarArray(p["pcd"] / 2,', 'polarArray(p["pcd"] / 4,', "pattern_2"),
    "uneven_spacing": ('0, 360, int(p["n_bolts"])', '0, 300, int(p["n_bolts"])', "pattern_2"),
    "bore_diameter_as_radius": ('circle(p["bore_d"] / 2)', 'circle(p["bore_d"])', "holes"),
    "blind_holes": ('.hole(p["bolt_d"])', '.hole(p["bolt_d"], 10)', "through"),
}


@pytest.mark.parametrize("name", list(SPACER_MUTANTS))
def test_spacer_mutants_fail(name, spacer_spec, tmp_path):
    old, new, must_fail = SPACER_MUTANTS[name]
    src = (REF / "wheel_spacer.py").read_text()
    assert old in src
    rep, _ = _evaluate(src.replace(old, new), spacer_spec, tmp_path)
    assert must_fail in {r.id for r in rep.failed()}, rep.table()


def test_hat_too_thin_fails_engineering(hat_spec, tmp_path):
    src = (REF / "hat_bracket.py").read_text().replace('"t": 3.0', '"t": 1.5')
    rep, _ = _evaluate(src, hat_spec, tmp_path)
    assert "engineering" in {r.id for r in rep.failed()}, rep.table()


def test_engineering_numbers_match_hand_calc():
    from cadagent.engineering import cantilever, size_thickness
    r = cantilever(1.0, 30, 40, 3.0)
    assert 125 < r["f1_Hz"] < 140 and 45 < r["stress_MPa"] < 53
    assert cantilever(1.0, 30, 40, 2.0)["f1_Hz"] < 100
    assert size_thickness(1.0, 30, 40)["chosen"]["t_mm"] == 3.0


def test_unseen_part_type_is_checked_generically(tmp_path):
    """No part-type knowledge: a T-shaped stand is checked from its generic spec alone."""
    from cadagent.schemas import HoleGroup, Param, PartSpec
    from cadagent.config import PROMPTS_DIR
    spec = PartSpec(name="T stand", description="base plate with a vertical rib",
                    params=[Param(name=k, value=v) for k, v in {"base_l": 120, "base_w": 80, "base_t": 10}.items()],
                    thickness_param="base_t", envelopes=[[120, 80, 70]],
                    holes=[HoleGroup(count=4, diameter=9), HoleGroup(count=1, diameter=12)])
    src = (PROMPTS_DIR / "example_plate.py").read_text()
    rep, _ = _evaluate(src, spec, tmp_path)
    assert rep.passed and len(rep.results) >= 6, rep.table()
    (tmp_path / "bad").mkdir()
    bad, _ = _evaluate(src.replace('"corner_hole_d": 9.0', '"corner_hole_d": 4.5'), spec, tmp_path / "bad")
    assert "holes" in {r.id for r in bad.failed()}
