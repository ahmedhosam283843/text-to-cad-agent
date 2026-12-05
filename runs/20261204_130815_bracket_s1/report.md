# bracket: failed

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

## Checks (attempt 1, the best one)

| check | hard | pass | measured | expected |
|---|---|---|---|---|
| execution | Y | FAIL | api | runs |

## Attempts (code, render and checks in attempt_NN/)

| # | result | score | failed checks |
|---|---|---|---|
| 1 | api | 0.00 | execution |
| 2 | geometry | 0.00 | valid_solid, parametric, bbox, holes, through, wall, thickness |
| 3 | geometry | 0.00 | valid_solid, parametric, bbox, holes, through, wall, thickness |
| 4 | api | 0.00 | execution |
| 5 | api | 0.00 | execution |

Model qwen2.5-coder:7b: 9 LLM calls, 17540 in / 3139 out tokens, 390 s. Full record: log.jsonl.
