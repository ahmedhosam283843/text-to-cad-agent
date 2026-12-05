# Attempt 5: FAIL

| check | hard | pass | measured | expected |
|---|---|---|---|---|
| valid_solid | Y | PASS | solids=1 valid=True closed=True watertight=True | solids=1 valid closed watertight |
| parametric | Y | PASS | base_thickness+1 -> dV=+1585.9, valid=True | valid, dV>0 |
| holes | Y | FAIL | 1xØ6.0 | 3xØ6.0 |
| through | Y | FAIL | min length 6.00, partial=1 | >= 5.90, all complete |
| wall | Y | PASS | p1=3.0 min=3.0 | >= 2.85 |
| thickness | Y | PASS | median 6.0 | 6 ± 5% |
| engineering | Y | FAIL | t=3.0 f1=43.4Hz SF=1.69 | f1>=100.0 SF>=2.0 |
