# Attempt 1: FAIL

| check | hard | pass | measured | expected |
|---|---|---|---|---|
| valid_solid | Y | PASS | solids=1 valid=True closed=True watertight=True | solids=1 valid closed watertight |
| parametric | Y | PASS | disc_thickness+1 -> dV=+13908.4, valid=True | valid, dV>0 |
| bbox | Y | PASS | [150.00, 150.00, 20.00] | [150.00, 150.00, 20.00] |
| holes | Y | PASS | 5xØ15.0, 1xØ65.0 | 5xØ15.0, 1xØ65.0 |
| through | Y | FAIL | min length 20.00, partial=6 | >= 19.90, all complete |
| pattern_1 | Y | FAIL | circle 64.50, spread 0.00, max gap dev 0.00 deg | circle 129, 72 deg spacing |
| wall | Y | PASS | p1=20.0 min=20.0 | >= 2.85 |
| thickness | Y | PASS | median 20.0 | 20 ± 5% |
