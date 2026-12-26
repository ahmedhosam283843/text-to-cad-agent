# wheel_spacer: success

## Spec

> Wheel spacer: disc 150 mm diameter, 20 mm thick, center bore 65 mm diameter, 5 bolt holes each 15 mm diameter.

## Final parameters

| param | value | source | note |
|---|---|---|---|
| outer_diameter_mm | 150 | spec |  |
| thickness_mm | 20 | spec |  |
| center_bore_diameter_mm | 65 | spec |  |
| bolt_hole_diameter_mm | 15 | spec |  |
| bolt_hole_count | 5 | spec |  |

## Checks (attempt 2, the best one)

| check | hard | pass | measured | expected |
|---|---|---|---|---|
| valid_solid | Y | PASS | solids=1 valid=True closed=True watertight=True | solids=1 valid closed watertight |
| parametric | Y | PASS | thickness_mm+1 -> dV=+13469.6, valid=True | valid, dV>0 |
| bbox | Y | PASS | [150.00, 150.00, 20.00] | [150.00, 150.00, 20.00] |
| holes | Y | PASS | 5xØ15.0, 1xØ65.0 | 1xØ65.0, 5xØ15.0 |
| through | Y | PASS | min length 20.00, partial=0 | >= 19.90, all complete |
| wall | Y | PASS | p1=3.053 min=2.98 | >= 2.85 |
| thickness | Y | PASS | median 20.0 | 20 ± 5% |

## Attempts (code, render and checks in attempt_NN/)

| # | result | score | failed checks |
|---|---|---|---|
| 1 | geometry | 0.86 | through |
| 2 | pass | 1.00 |  |

## Vision model (qwen3.5:9b): what it saw, given to repair

- attempt 1: The part consists of a single main disc-shaped plate that lies flat. It has a central circular hole running through it, making it a ring or washer-like shape. The outer edge of this disc is interrupted by several rectangular cutouts or slots that are machined into the face and extend partially through the thickness of the plate. There is one large central hole in the middle of the disc piece. Additionally, there are multiple smaller holes located on the outer perimeter of the disc; these are not simple through-holes but rather rectangular slots cut into the face of the part, which appear to be open to the outside edge.

Model gpt-oss:20b: 4 LLM calls, 5252 in / 1681 out tokens, 149 s. Full record: log.jsonl.
