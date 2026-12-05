# Evaluation results

Model(s): qwen2.5-coder:7b + qwen3:8b. Every spec is run once per seed in `--auto` mode (default answers to the
clarifying questions). Success = all hard checks pass within the attempt limit.

## Success rate, attempts and cost per spec

| model | spec | runs | success rate | first-try success | mean attempts | attempts when successful | tokens in / out | LLM time s | wall time s | hosted-equiv $ |
|---|---|---|---|---|---|---|---|---|---|---|
| qwen2.5-coder:7b + qwen3:8b | bracket | 5 | 0% | 0% | 5.0 | nan | 15746 / 3054 | 331 | 372 | 0.093 |
| qwen2.5-coder:7b + qwen3:8b | sensor_bracket | 5 | 0% | 0% | 5.0 | nan | 17151 / 4563 | 484 | 524 | 0.120 |
| qwen2.5-coder:7b + qwen3:8b | wheel_spacer | 5 | 100% | 40% | 2.2 | 2.2 | 8693 / 2178 | 257 | 281 | 0.059 |
| qwen2.5-coder:7b + qwen3:8b | **all specs** | 15 | 33% | 13% | 4.1 | 2.2 | 13863 / 3265 | 357 | 392 | 0.091 |

Cost: the local model has no API fee, so the cost of a spec is its run time and tokens. `hosted-equiv $` is what the same tokens would cost on a hosted model at $3 / $15 per million input / output tokens. `attempts when successful` is nan if no run succeeded.

## Typical failure modes

What was still wrong in the exported model of runs that did not succeed (share of those runs):

| spec | failed runs | still failing at the end |
|---|---|---|
| bracket | 5 / 5 | geom:through (80%), geom:bbox (80%), geom:holes (60%), geom:wall (20%) |
| sensor_bracket | 5 / 5 | geom:through (100%), geom:engineering (100%), geom:thickness (40%), geom:valid_solid (40%) |
| wheel_spacer | 0 / 5 | - |

All failed attempts, by failure mode:

| failure mode | meaning | attempts | share |
|---|---|---|---|
| geom:through | holes blind, overlapping, or breaking out of an edge | 38 | 18% |
| geom:holes | wrong number or diameter of holes | 29 | 14% |
| geom:thickness | wrong wall/plate thickness | 26 | 13% |
| geom:valid_solid | not one closed solid (pieces not joined) | 23 | 11% |
| geom:wall | material too thin somewhere (e.g. around holes) | 20 | 10% |
| geom:parametric | not parametric (changing a parameter breaks or ignores it) | 18 | 9% |
| geom:bbox | wrong overall size or proportions | 18 | 9% |
| geom:engineering | too flexible or weak for the load | 15 | 7% |
| api | calls a CadQuery function that does not exist, or with wrong arguments | 9 | 4% |
| runtime | Python error in the generated code | 7 | 3% |
| geom:pattern | hole circle off-centre, wrong diameter or uneven spacing | 4 | 2% |
