# Attempt 2: FAIL

| check | hard | pass | measured | expected |
|---|---|---|---|---|
| valid_solid | Y | PASS | solids=1 valid=True closed=True watertight=True | solids=1 valid closed watertight |
| parametric | Y | PASS | plate_thickness+1 -> dV=+6371.7, valid=True | valid, dV>0 |
| bbox | Y | FAIL | [80.00, 40.00, 10.00] | [80.00, 40.00, 40.00] |
| holes | Y | FAIL | 1xØ6.0 | 4xØ6.0 |
| through | Y | FAIL | min length 10.00, partial=1 | >= 4.90, all complete |
| wall | Y | PASS | p1=10.0 min=7.005 | >= 2.85 |
| thickness | Y | FAIL | median 10.0 | 5 ± 5% |
