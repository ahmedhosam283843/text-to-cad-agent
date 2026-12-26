# sensor_bracket: partial

## Spec

> A lightweight bracket to mount a 1 kg sensor on a flat body panel.

## Clarifications (defaults, --auto)

```
Round 1, open items:
  1. wall thickness of the load-carrying section -> proposed default: 2.5 mm
Customer's answer: (none: accept all proposed defaults)

Round 2, open items:
  1. the overall shape and every main dimension -> proposed default: A flat rectangular plate 100 mm long × 50 mm wide × 2.5 mm thick, with a single central mounting bore 10 mm in diameter; the bore is centered 45 mm from each long edge and 25 mm from each short edge, giving a 20 mm edge distance to the nearest plate edge. The plate has a 4.5 mm clearance hole for an M4 fastener to attach the bracket to the body panel.
Customer's answer: (none: accept all proposed defaults)
```

## Final parameters

| param | value | source | note |
|---|---|---|---|
| length_mm | 100 | spec |  |
| width_mm | 50 | spec |  |
| thickness_mm | 2.5 | spec |  |
| bore_diameter_mm | 10 | spec |  |
| bore_offset_x_mm | 45 | spec |  |
| bore_offset_y_mm | 25 | spec |  |
| clearance_hole_diameter_mm | 4.5 | spec |  |

## Checks (attempt 1, the best one)

| check | hard | pass | measured | expected |
|---|---|---|---|---|
| valid_solid | Y | PASS | solids=1 valid=True closed=True watertight=True | solids=1 valid closed watertight |
| parametric | Y | PASS | thickness_mm+1 -> dV=+4921.5, valid=True | valid, dV>0 |
| bbox | Y | PASS | [100.00, 50.00, 2.50] | [100.00, 50.00, 2.50] |
| holes | Y | FAIL | 1xØ10.0 | 1xØ10.0, 1xØ4.5 |
| through | Y | PASS | min length 2.50, partial=0 | >= 2.40, all complete |
| wall | Y | PASS | p1=2.5 min=2.5 | >= 2.375 |
| thickness | Y | PASS | median 2.5 | 2.5 ± 5% |

## Attempts (code, render and checks in attempt_NN/)

| # | result | score | failed checks |
|---|---|---|---|
| 1 | geometry | 0.86 | holes |
| 2 | geometry | 0.86 | holes |
| 3 | geometry | 0.86 | holes |
| 4 | geometry | 0.86 | holes |
| 5 | geometry | 0.86 | holes |

## Vision model (qwen3.5:9b): what it saw, given to repair

- attempt 1: A single rectangular plate lies flat, oriented diagonally across the view. Its long edges run from the lower-left to upper-right of the frame. One circular hole is centered on the top face of the plate. The hole does not extend through to the bottom or touch any edge.
- attempt 2: A single rectangular plate lies flat, oriented diagonally across the view. Its long edges run from the lower-left to upper-right of the frame. One circular hole is centered on the top face of the plate. The hole does not extend through to the bottom or touch any edge.
- attempt 3: A single rectangular plate lies flat, oriented diagonally across the view. Its long edges run from the lower-left to upper-right of the frame. One circular hole is centered on the top face of the plate. The hole does not extend through to the bottom or touch any edge.
- attempt 4: A single rectangular plate lies flat, oriented diagonally across the view. Its long edges run from the lower-left to upper-right of the frame. One circular hole is centered on the top face of the plate. The hole does not extend through to the bottom or touch any edge.

Model gpt-oss:20b: 14 LLM calls, 15790 in / 4956 out tokens, 517 s. Full record: log.jsonl.
