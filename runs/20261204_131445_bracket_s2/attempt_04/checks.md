# Attempt 4: FAIL

| check | hard | pass | measured | expected |
|---|---|---|---|---|
| valid_solid | Y | FAIL | solids=2 valid=True closed=True watertight=False | solids=1 valid closed watertight |
| parametric | Y | FAIL | plate_thickness+1 -> dV=+7943.5, valid=True | valid, dV>0 |
| bbox | Y | FAIL | [85.00, 85.00, 80.00] | [80.00, 40.00, 40.00] |
| holes | Y | FAIL | 2xØ6.0 | 4xØ6.0 |
| through | Y | FAIL | min length 10.00, partial=2 | >= 4.90, all complete |
| wall | Y | FAIL | p1=None min=None | >= 2.85 |
| thickness | Y | FAIL | median None | 5 ± 5% |
