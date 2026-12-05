# Attempt 4: FAIL

| check | hard | pass | measured | expected |
|---|---|---|---|---|
| valid_solid | Y | PASS | solids=1 valid=True closed=True watertight=True | solids=1 valid closed watertight |
| parametric | Y | PASS | plate_thickness+1 -> dV=+5960.0, valid=True | valid, dV>0 |
| bbox | Y | FAIL | [80.00, 45.00, 40.00] | [80.00, 40.00, 40.00] |
| holes | Y | FAIL | none | 4xØ6.0 |
| through | Y | FAIL | min length 0.00, partial=0 | >= 4.90, all complete |
| wall | Y | PASS | p1=5.0 min=5.0 | >= 2.85 |
| thickness | Y | PASS | median 5.0 | 5 ± 5% |
