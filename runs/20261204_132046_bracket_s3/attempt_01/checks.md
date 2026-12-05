# Attempt 1: FAIL

| check | hard | pass | measured | expected |
|---|---|---|---|---|
| valid_solid | Y | PASS | solids=1 valid=True closed=True watertight=True | solids=1 valid closed watertight |
| parametric | Y | PASS | plate_thickness+1 -> dV=+4778.8, valid=True | valid, dV>0 |
| bbox | Y | FAIL | [120.00, 40.00, 5.00] | [80.00, 40.00, 40.00] |
| holes | Y | FAIL | 2xØ6.0 | 4xØ6.0 |
| through | Y | FAIL | min length 5.00, partial=2 | >= 4.90, all complete |
| wall | Y | PASS | p1=5.0 min=4.197 | >= 2.85 |
| thickness | Y | PASS | median 5.0 | 5 ± 5% |
