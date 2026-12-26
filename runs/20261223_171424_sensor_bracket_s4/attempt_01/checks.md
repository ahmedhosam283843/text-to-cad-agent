# Attempt 1: FAIL

| check | hard | pass | measured | expected |
|---|---|---|---|---|
| valid_solid | Y | PASS | solids=1 valid=True closed=True watertight=True | solids=1 valid closed watertight |
| parametric | Y | PASS | thickness_mm+1 -> dV=+4912.7, valid=True | valid, dV>0 |
| bbox | Y | PASS | [100.00, 50.00, 2.50] | [100.00, 50.00, 2.50] |
| holes | Y | PASS | 1xØ4.5, 1xØ10.0 | 1xØ10.0, 1xØ4.5 |
| through | Y | FAIL | min length 2.50, partial=2 | >= 2.40, all complete |
| wall | Y | PASS | p1=2.5 min=2.5 | >= 2.375 |
| thickness | Y | PASS | median 2.5 | 2.5 ± 5% |

## Vision model (qwen3.5:9b), iso.png

- Pieces: A single rectangular plate lies flat, oriented diagonally across the view. Its top face is visible as a large blue rectangle, and its thin side edges are also visible along the left and right sides of the plate.
- Holes: One circular hole is located near the center of the plate’s top face. The hole does not run into another piece or off an edge; it is fully contained within the plate.
