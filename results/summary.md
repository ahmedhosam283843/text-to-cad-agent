# Evaluation results

Model(s): gpt-oss:20b + critic qwen3.5:9b (think low). Every spec is run once per seed in `--auto` mode (default answers to the
clarifying questions). Success = all hard checks pass within the attempt limit.

## Success rate, attempts and cost per spec

| model | spec | runs | success rate | first-try success | mean attempts | attempts when successful | tokens in / out | LLM time s | wall time s | hosted-equiv $ |
|---|---|---|---|---|---|---|---|---|---|---|
| gpt-oss:20b + critic qwen3.5:9b (think low) | bracket | 5 | 0% | 0% | 5.0 | nan | 15361 / 9385 | 629 | 660 | 0.187 |
| gpt-oss:20b + critic qwen3.5:9b (think low) | sensor_bracket | 5 | 40% | 0% | 3.0 | 2.0 | 12420 / 4172 | 325 | 343 | 0.100 |
| gpt-oss:20b + critic qwen3.5:9b (think low) | wheel_spacer | 5 | 100% | 60% | 1.6 | 1.6 | 4616 / 1820 | 102 | 113 | 0.041 |
| gpt-oss:20b + critic qwen3.5:9b (think low) | **all specs** | 15 | 47% | 20% | 3.2 | 1.7 | 10799 / 5125 | 352 | 372 | 0.109 |

Cost: the local model has no API fee, so the cost of a spec is its run time and tokens. `hosted-equiv $` is what the same tokens would cost on a hosted model at $3 / $15 per million input / output tokens. `attempts when successful` is nan if no run succeeded.

## Typical failure modes

What was still wrong in the exported model of runs that did not succeed (share of those runs):

| spec | failed runs | still failing at the end |
|---|---|---|
| bracket | 5 / 5 | geom:holes (100%), geom:bbox (100%) |
| sensor_bracket | 3 / 5 | geom:holes (100%) |
| wheel_spacer | 0 / 5 | - |

All failed attempts, by failure mode:

| failure mode | meaning | attempts | share |
|---|---|---|---|
| geom:holes | wrong number or diameter of holes | 37 | 53% |
| geom:bbox | wrong overall size or proportions | 20 | 29% |
| geom:through | holes blind, overlapping, or breaking out of an edge | 6 | 9% |
| geom:thickness | wrong wall/plate thickness | 4 | 6% |
| geom:parametric | not parametric (changing a parameter breaks or ignores it) | 2 | 3% |
| geom:valid_solid | not one closed solid (pieces not joined) | 1 | 1% |
