# wheel_spacer: success

## Spec

> Wheel spacer: disc 150 mm diameter, 20 mm thick, center bore 65 mm diameter, 5 bolt holes each 15 mm diameter.

## Clarifications (defaults, --auto)

```
Round 1, open items:
  1. diameter of the circle the 5 x 15 mm holes sit on (the parser read 135 mm, which does not fit inside the 150 mm part with 3 mm of material around the holes) -> proposed default: 135 mm
Customer's answer: (none: accept all proposed defaults)

Round 2, open items:
  1. diameter of the circle the 5 x 15 mm holes sit on (the parser read 135 mm, which does not fit inside the 150 mm part with 3 mm of material around the holes) -> proposed default: 129 mm
Customer's answer: (none: accept all proposed defaults)
```

## Final parameters

| param | value | source | note |
|---|---|---|---|
| disc_diameter | 150 | spec |  |
| disc_thickness | 20 | spec |  |
| center_bore_diameter | 65 | spec |  |
| bolt_hole_diameter | 15 | spec |  |
| bolt_circle_diameter | 129 | assumed |  |

Assumptions:
- ignored material 'steel': not in the text
- ignored mass budget 250 g: not in the text

## Checks (attempt 4, the best one)

| check | hard | pass | measured | expected |
|---|---|---|---|---|
| valid_solid | Y | PASS | solids=1 valid=True closed=True watertight=True | solids=1 valid closed watertight |
| parametric | Y | PASS | disc_thickness+1 -> dV=+13469.6, valid=True | valid, dV>0 |
| bbox | Y | PASS | [150.00, 150.00, 20.00] | [150.00, 150.00, 20.00] |
| holes | Y | PASS | 5xØ15.0, 1xØ65.0 | 5xØ15.0, 1xØ65.0 |
| through | Y | PASS | min length 20.00, partial=0 | >= 19.90, all complete |
| pattern_1 | Y | PASS | circle 129.00, spread 0.00, max gap dev 0.00 deg | circle 129, 72 deg spacing |
| wall | Y | PASS | p1=3.053 min=2.98 | >= 2.85 |
| thickness | Y | PASS | median 20.0 | 20 ± 5% |

## Attempts (code, render and checks in attempt_NN/)

| # | result | score | failed checks |
|---|---|---|---|
| 1 | geometry | 0.75 | through, pattern_1 |
| 2 | geometry | 0.62 | holes, through, pattern_1 |
| 3 | geometry | 0.75 | holes, pattern_1 |
| 4 | pass | 1.00 |  |

Model qwen2.5-coder:7b: 10 LLM calls, 14737 in / 2931 out tokens, 369 s. Full record: log.jsonl.
