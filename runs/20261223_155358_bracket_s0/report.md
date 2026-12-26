# bracket: partial

## Spec

> L-shaped bracket made from 5 mm plate, legs 80 × 40 mm, width 40 mm, two 6 mm diameter holes in each leg.

## Clarifications (defaults, --auto)

```
Round 1, open items:
  1. Exact positions of the holes along each leg (e.g., distance from the corner or from the end of the leg). -> proposed default: Place the two holes in each leg 20 mm from the L‑corner and 60 mm from the L‑corner (i.e., 20 mm and 60 mm along the 80 mm leg length).
Customer's answer: (none: accept all proposed defaults)
```

## Final parameters

| param | value | source | note |
|---|---|---|---|
| plate_thickness | 5 | spec |  |
| leg_length | 80 | spec |  |
| leg_width | 40 | spec |  |
| hole_diameter | 6 | spec |  |
| hole_offset_1 | 20 | spec |  |
| hole_offset_2 | 60 | spec |  |

## Checks (attempt 1, the best one)

| check | hard | pass | measured | expected |
|---|---|---|---|---|
| valid_solid | Y | PASS | solids=1 valid=True closed=True watertight=True | solids=1 valid closed watertight |
| parametric | Y | PASS | plate_thickness+1 -> dV=+1571.7, valid=True | valid, dV>0 |
| bbox | Y | FAIL | [40.00, 40.00, 5.00] | [80.00, 40.00, 5.00] |
| holes | Y | FAIL | 1xØ6.0 | 4xØ6.0 |
| through | Y | PASS | min length 5.00, partial=0 | >= 4.90, all complete |
| wall | Y | PASS | p1=5.0 min=5.0 | >= 2.85 |
| thickness | Y | PASS | median 5.0 | 5 ± 5% |

## Attempts (code, render and checks in attempt_NN/)

| # | result | score | failed checks |
|---|---|---|---|
| 1 | geometry | 0.71 | bbox, holes |
| 2 | geometry | 0.57 | bbox, holes, through |
| 3 | geometry | 0.71 | bbox, holes |
| 4 | geometry | 0.43 | valid_solid, parametric, holes, through |
| 5 | geometry | 0.71 | bbox, holes |

## Vision model (qwen3.5:9b): what it saw, given to repair

- attempt 1: There is one main piece: a flat, rectangular plate with rounded corners. It lies flat (its largest face is horizontal). On the top surface of this single plate, there is one circular hole located near the center. The hole does not run into another hole or off an edge; it is fully contained within the plate's surface.
- attempt 2: There is one main plate that lies flat. It has two cutouts along its edges: one near the front-left corner and another near the back-right corner, both appearing as semi-circular notches removed from the edge of the plate. The two cutouts are open to the outside — they do not run into each other or off an edge in a way that creates internal voids; they are simply material removed from the perimeter of the plate.
- attempt 3: There is one main piece: a flat, rectangular plate with rounded corners. It lies flat (its largest face is horizontal). On the top surface of this single plate, there is one circular hole located near the center. The hole does not run into another hole or off an edge; it is fully contained within the plate's surface.
- attempt 4: There are two separate rectangular plates. The plate on the left lies flat and has no visible features. The plate on the right also lies flat but has a small, shallow notch or cutout along one of its long edges. 

Model gpt-oss:20b: 13 LLM calls, 17518 in / 11399 out tokens, 856 s. Full record: log.jsonl.
