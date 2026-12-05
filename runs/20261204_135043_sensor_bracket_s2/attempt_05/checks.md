# Attempt 5: FAIL

| check | hard | pass | measured | expected |
|---|---|---|---|---|
| valid_solid | Y | FAIL | solids=4 valid=True closed=True watertight=False | solids=1 valid closed watertight |
| parametric | Y | PASS | base_thickness+1 -> dV=+896.8, valid=True | valid, dV>0 |
| holes | Y | FAIL | 4xØ6.0 | 3xØ6.0 |
| through | Y | FAIL | min length 6.00, partial=2 | >= 5.90, all complete |
| wall | Y | FAIL | p1=None min=None | >= 2.85 |
| thickness | Y | FAIL | median None | 6 ± 5% |
| engineering | Y | FAIL | no thickness |  |
