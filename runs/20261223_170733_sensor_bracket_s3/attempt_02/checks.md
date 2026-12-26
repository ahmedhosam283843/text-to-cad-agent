# Attempt 2: FAIL

| check | hard | pass | measured | expected |
|---|---|---|---|---|
| valid_solid | Y | PASS | solids=1 valid=True closed=True watertight=True | solids=1 valid closed watertight |
| parametric | Y | PASS | thickness_mm+1 -> dV=+4921.5, valid=True | valid, dV>0 |
| bbox | Y | PASS | [100.00, 50.00, 2.50] | [100.00, 50.00, 2.50] |
| holes | Y | FAIL | 1xØ10.0 | 1xØ10.0, 1xØ4.5 |
| through | Y | PASS | min length 2.50, partial=0 | >= 2.40, all complete |
| wall | Y | PASS | p1=2.5 min=2.5 | >= 2.375 |
| thickness | Y | PASS | median 2.5 | 2.5 ± 5% |

## Vision model (qwen3.5:9b), iso.png

- Pieces: A single rectangular plate lies flat, oriented diagonally across the view. Its long edges run from the lower-left to upper-right of the frame.
- Holes: One circular hole is centered on the top face of the plate. The hole does not extend through to the bottom or touch any edge.
