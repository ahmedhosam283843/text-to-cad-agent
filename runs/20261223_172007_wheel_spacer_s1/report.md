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

## Checks (attempt 3, the best one)

| check | hard | pass | measured | expected |
|---|---|---|---|---|
| valid_solid | Y | PASS | solids=1 valid=True closed=True watertight=True | solids=1 valid closed watertight |
| parametric | Y | PASS | thickness_mm+1 -> dV=+13469.6, valid=True | valid, dV>0 |
| bbox | Y | PASS | [150.00, 150.00, 20.00] | [150.00, 150.00, 20.00] |
| holes | Y | PASS | 5xØ15.0, 1xØ65.0 | 1xØ65.0, 5xØ15.0 |
| through | Y | PASS | min length 20.00, partial=0 | >= 19.90, all complete |
| wall | Y | PASS | p1=5.203 min=5.005 | >= 2.85 |
| thickness | Y | PASS | median 20.0 | 20 ± 5% |

## Attempts (code, render and checks in attempt_NN/)

| # | result | score | failed checks |
|---|---|---|---|
| 1 | geometry | 0.86 | through |
| 2 | geometry | 0.86 | through |
| 3 | pass | 1.00 |  |

## Vision model (qwen3.5:9b): what it saw, given to repair

- attempt 1: A single flat disc-shaped plate lies horizontally. It has a central raised ring structure that stands up from its surface, forming a hollow center. The central raised ring contains four cutouts: two are circular holes on opposite sides of the ring, and two are semi-circular notches along the inner curved edge of the ring. All these openings connect through to the main central void of the part.
- attempt 2: A single flat disc-shaped plate lies horizontally. It has a central raised ring structure that stands up from its surface, forming a hollow center. The central raised ring contains four cutouts: two are circular holes on opposite sides of the ring, and two are semi-circular notches along the inner curved edge of the ring. All these openings connect through to the main central void of the part.

Model gpt-oss:20b: 6 LLM calls, 7835 in / 2855 out tokens, 275 s. Full record: log.jsonl.
