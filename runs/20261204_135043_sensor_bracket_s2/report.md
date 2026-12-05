# sensor_bracket: partial

## Spec

> A lightweight bracket to mount a 1 kg sensor on a flat body panel.

## Clarifications (defaults, --auto)

```
Round 1, open items:
  1. diameter of the 2 holes (base) (not stated; the parser guessed 6 mm) -> proposed default: 6 mm
  2. diameter of the 1 holes (arm) (not stated; the parser guessed 6 mm) -> proposed default: 6 mm
  3. diameter of the circle the 2 x 6 mm holes sit on (not stated; the parser guessed 20 mm) -> proposed default: 20 mm
  4. wall thickness of the load-carrying section -> proposed default: 3.0 mm
Customer's answer: (none: accept all proposed defaults)

Round 2, open items:
  1. arm_length (not stated; the parser guessed 50 mm) -> proposed default: 50 mm
  2. base_width (not stated; the parser guessed 40 mm) -> proposed default: 40 mm
Customer's answer: (none: accept all proposed defaults)
```

## Final parameters

| param | value | source | note |
|---|---|---|---|
| base_width | 40 | assumed |  |
| base_thickness | 6 | assumed | engineering sizing |
| arm_length | 50 | assumed |  |
| arm_thickness | 3 | assumed |  |
| arm_width | 20 | assumed |  |
| hole_base_diameter | 6 | assumed |  |
| hole_arm_diameter | 6 | assumed |  |
| pcd_base_holes | 20 | assumed |  |
| load_lever_arm | 50 | assumed |  |
| load_wall_thickness | 3 | assumed |  |

Assumptions:
- The bracket is made of lightweight aluminum.
- The base is a rectangular plate with two round holes for mounting.
- The arm is a rectangular plate with one round hole for attaching the sensor.
- The arm is perpendicular to the base and extends outward.
- The load is mounted at the end of the arm, with the lever arm measured from the mounting point to the center of the sensor.
- The load-carrying wall is the arm, with a width of 20 mm.
- left out load_mass = 1: not in the text or the answers
- ignored mass budget 100 g: not in the text
- ignored overall size(s) [[50.0, 40.0, 30.0]]: not implied by the stated dimensions
- base_thickness raised to 6.0 mm by the engineering check (f1 122.9 Hz, SF 6.75)

## Checks (attempt 2, the best one)

| check | hard | pass | measured | expected |
|---|---|---|---|---|
| valid_solid | Y | FAIL | solids=3 valid=True closed=True watertight=False | solids=1 valid closed watertight |
| parametric | Y | FAIL | base_thickness+1 -> dV=+1472.0, valid=True | valid, dV>0 |
| holes | Y | PASS | 3xØ6.0, 1xØ20.0 | 3xØ6.0 |
| through | Y | FAIL | min length 3.00, partial=2 | >= 5.90, all complete |
| wall | Y | FAIL | p1=None min=None | >= 2.85 |
| thickness | Y | FAIL | median None | 6 ± 5% |
| engineering | Y | FAIL | no thickness |  |

## Attempts (code, render and checks in attempt_NN/)

| # | result | score | failed checks |
|---|---|---|---|
| 1 | geometry | 0.00 | valid_solid, parametric, holes, through, wall, thickness, engineering |
| 2 | geometry | 0.14 | valid_solid, parametric, through, wall, thickness, engineering |
| 3 | runtime | 0.00 | execution |
| 4 | runtime | 0.00 | execution |
| 5 | geometry | 0.14 | valid_solid, holes, through, wall, thickness, engineering |

Model qwen2.5-coder:7b: 10 LLM calls, 16228 in / 4395 out tokens, 527 s. Full record: log.jsonl.
