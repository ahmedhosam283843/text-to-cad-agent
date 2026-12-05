# bracket: partial

## Spec

> L-shaped bracket made from 5 mm plate, legs 80 × 40 mm, width 40 mm, two 6 mm diameter holes in each leg.

## Clarifications (defaults, --auto)

```
Round 1, open items:
  1. horizontal_leg_length (the parser read 4 mm, which is not in the text) -> proposed default: 40 mm
Customer's answer: (none: accept all proposed defaults)
```

## Final parameters

| param | value | source | note |
|---|---|---|---|
| plate_thickness | 5 | spec |  |
| horizontal_leg_length | 40 | assumed |  |
| vertical_leg_length | 80 | spec |  |
| leg_width | 40 | spec |  |
| hole_diameter | 6 | spec |  |

Assumptions:
- The horizontal leg length was assumed to be 40 mm based on the proposed default, as it was not explicitly stated in the original text.
- ignored material 'steel': not in the text
- ignored mass budget 120 g: not in the text

## Checks (attempt 2, the best one)

| check | hard | pass | measured | expected |
|---|---|---|---|---|
| valid_solid | Y | FAIL | solids=2 valid=True closed=True watertight=False | solids=1 valid closed watertight |
| parametric | Y | FAIL | plate_thickness+1 -> dV=+6214.9, valid=True | valid, dV>0 |
| bbox | Y | FAIL | [120.00, 45.00, 45.00] | [80.00, 40.00, 40.00] |
| holes | Y | PASS | 4xØ6.0 | 4xØ6.0 |
| through | Y | FAIL | min length 10.00, partial=4 | >= 4.90, all complete |
| wall | Y | FAIL | p1=None min=None | >= 2.85 |
| thickness | Y | FAIL | median None | 5 ± 5% |

## Attempts (code, render and checks in attempt_NN/)

| # | result | score | failed checks |
|---|---|---|---|
| 1 | geometry | 0.00 | valid_solid, parametric, bbox, holes, through, wall, thickness |
| 2 | geometry | 0.14 | valid_solid, parametric, bbox, through, wall, thickness |
| 3 | geometry | 0.14 | valid_solid, parametric, bbox, through, wall, thickness |
| 4 | geometry | 0.00 | valid_solid, parametric, bbox, holes, through, wall, thickness |
| 5 | api | 0.00 | execution |

Model qwen2.5-coder:7b: 8 LLM calls, 14967 in / 2711 out tokens, 357 s. Full record: log.jsonl.
