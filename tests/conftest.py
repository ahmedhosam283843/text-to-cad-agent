import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import pytest  # noqa: E402

from cadagent.schemas import HoleGroup, LoadCase, Param, PartSpec  # noqa: E402

REF = ROOT / "tests" / "reference_models"


def _params(d):
    return [Param(name=k, value=v) for k, v in d.items()]


# These fixtures are what a correct (generic) parse of each spec text looks like.
@pytest.fixture
def bracket_spec():
    return PartSpec(name="L bracket", description="two flat legs of one plate joined at a right angle",
                    params=_params({"leg_a": 80, "leg_b": 40, "width": 40, "t": 5, "hole_d": 6}),
                    thickness_param="t", envelopes=[[80, 40, 40], [80, 45, 40]],
                    holes=[HoleGroup(count=2, diameter=6, location="first leg"),
                           HoleGroup(count=2, diameter=6, location="second leg")])


@pytest.fixture
def spacer_spec():
    return PartSpec(name="wheel spacer", description="flat disc with a centre bore and a bolt circle",
                    params=_params({"od": 150, "thickness": 20, "bore_d": 65, "bolt_d": 15, "pcd": 120}),
                    thickness_param="thickness", envelopes=[[150, 150, 20]],
                    holes=[HoleGroup(count=1, diameter=65, location="centre", pattern="single"),
                           HoleGroup(count=5, diameter=15, location="bolt circle", pattern="circular", pcd=120)])


@pytest.fixture
def hat_spec():
    return PartSpec(name="sensor bracket", description="hat-shaped sheet bracket: two flanges and a raised platform",
                    params=_params({"t": 3, "width": 50, "top_len": 60, "height": 30, "flange_len": 20}),
                    thickness_param="t", envelopes=[[100, 50, 30]],
                    holes=[HoleGroup(count=4, diameter=4.5, location="platform"),
                           HoleGroup(count=4, diameter=5.5, location="flanges")],
                    material="Al 6061-T6", mass_budget_g=150,
                    load=LoadCase(mass_kg=1.0, arm_mm=30, section_width_mm=50))
