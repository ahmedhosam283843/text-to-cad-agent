# wheel_spacer: success

## Spec

> Wheel spacer: disc 150 mm diameter, 20 mm thick, center bore 65 mm diameter, 5 bolt holes each 15 mm diameter.

## Clarifications (defaults, --auto)

```
Round 1, open items:
  1. Exact angular positions or pattern spacing of the five bolt holes around the outer edge. -> proposed default: Place the five holes at 72‑degree intervals (0°, 72°, 144°, 216°, 288°) around a circle centered on the disc’s center.
  2. diameter of the circle the 5 x 15 mm holes sit on -> proposed default: 90 mm (radius 45 mm).
Customer's answer: (none: accept all proposed defaults)
```

## Final parameters

| param | value | source | note |
|---|---|---|---|
| diameter | 150 | spec |  |
| thickness | 20 | spec |  |
| center_bore_diameter | 65 | spec |  |
| bolt_hole_diameter | 15 | spec |  |
| bolt_hole_radius | 45 | assumed |  |
| bolt_hole_pcd | 90 | assumed |  |

Assumptions:
- Bolt holes are placed at 0°, 72°, 144°, 216°, and 288° around the disc centre.
- The bolt‑hole circle has a radius of 45 mm (diameter 90 mm).

## Checks (attempt 1, the best one)

| check | hard | pass | measured | expected |
|---|---|---|---|---|
| valid_solid | Y | PASS | solids=1 valid=True closed=True watertight=True | solids=1 valid closed watertight |
| parametric | Y | PASS | thickness+1 -> dV=+18298.1, valid=True | valid, dV>0 |
| bbox | Y | PASS | [150.00, 150.00, 20.00] | [150.00, 150.00, 20.00] |
| holes | Y | PASS | 5xØ15.0, 1xØ65.0 | 1xØ65.0, 5xØ15.0 |
| through | Y | PASS | min length 20.00, partial=0 | >= 19.90, all complete |
| pattern_2 | Y | PASS | circle 90.00, spread 0.00, max gap dev 0.00 deg | circle 90, 72 deg spacing |
| wall | Y | PASS | p1=5.238 min=5.007 | >= 2.85 |
| thickness | Y | PASS | median 20.0 | 20 ± 5% |

## Attempts (code, render and checks in attempt_NN/)

| # | result | score | failed checks |
|---|---|---|---|
| 1 | pass | 1.00 |  |

Model gpt-oss:20b: 4 LLM calls, 3819 in / 1875 out tokens, 56 s. Full record: log.jsonl.
