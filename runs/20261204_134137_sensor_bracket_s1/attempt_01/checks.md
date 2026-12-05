# Attempt 1: FAIL

| check | hard | pass | measured | expected |
|---|---|---|---|---|
| valid_solid | Y | FAIL | solids=2 valid=True closed=True watertight=True | solids=1 valid closed watertight |
| parametric | Y | FAIL | base_thickness+1 -> dV=+1457.8, valid=True | valid, dV>0 |
| holes | Y | PASS | 3xØ6.0, 1xØ20.0 | 3xØ6.0 |
| through | Y | FAIL | min length 6.00, partial=2 | >= 5.90, all complete |
| wall | Y | PASS | p1=2.978 min=0.818 | >= 2.85 |
| thickness | Y | PASS | median 6.0 | 6 ± 5% |
| engineering | Y | FAIL | t=3.0 f1=43.4Hz SF=1.69 | f1>=100.0 SF>=2.0 |
