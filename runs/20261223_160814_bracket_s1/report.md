# bracket: partial

## Spec

> L-shaped bracket made from 5 mm plate, legs 80 × 40 mm, width 40 mm, two 6 mm diameter holes in each leg.

## Clarifications (defaults, --auto)

```
Round 1, open items:
  1. Exact positions of the holes along each leg (e.g., distance from the corner, spacing between holes). -> proposed default: Place the two holes in each leg centered on the 5 mm thickness, 20 mm from the L‑corner and 60 mm from the corner (i.e., 40 mm apart).
Customer's answer: (none: accept all proposed defaults)
```

## Final parameters

| param | value | source | note |
|---|---|---|---|
| plate_thickness_mm | 5 | spec |  |
| leg_length_mm | 80 | spec |  |
| leg_width_mm | 40 | spec |  |
| hole_diameter_mm | 6 | spec |  |
| hole_offset_from_corner_mm | 20 | spec |  |
| hole_spacing_mm | 40 | spec |  |

## Checks (attempt 1, the best one)

| check | hard | pass | measured | expected |
|---|---|---|---|---|
| valid_solid | Y | PASS | solids=1 valid=True closed=True watertight=True | solids=1 valid closed watertight |
| parametric | Y | PASS | plate_thickness_mm+1 -> dV=+4715.2, valid=True | valid, dV>0 |
| bbox | Y | FAIL | [80.00, 80.00, 5.00] | [80.00, 80.00, 40.00] |
| holes | Y | FAIL | 3xØ6.0 | 4xØ6.0 |
| through | Y | PASS | min length 5.00, partial=0 | >= 4.90, all complete |
| wall | Y | PASS | p1=5.0 min=5.0 | >= 2.85 |
| thickness | Y | PASS | median 5.0 | 5 ± 5% |

## Attempts (code, render and checks in attempt_NN/)

| # | result | score | failed checks |
|---|---|---|---|
| 1 | geometry | 0.71 | bbox, holes |
| 2 | geometry | 0.71 | holes, thickness |
| 3 | geometry | 0.71 | bbox, holes |
| 4 | geometry | 0.71 | bbox, holes |
| 5 | geometry | 0.71 | bbox, holes |

## Vision model (qwen3.5:9b): what it saw, given to repair

- attempt 1: There is one main plate that lies flat. It has a rectangular shape with a cutout along one long edge, giving it an L-like profile when viewed from above. The plate stands up slightly at its edges due to thickness. All three holes are on the top face of the single plate. They do not run into each other or off any edge; they are fully contained within the material.
- attempt 2: There is one main block-like piece that stands upright. It has a flat top surface and vertical side faces. The front face of this piece has a large, angular cutout or notch removed from its upper-left corner, creating an L-shaped profile on that side. On the top flat surface of the single piece, there are two small circular holes. They are positioned along the centerline of the block's length, with one near the front edge and one near the back edge. Neither hole runs into another hole or off an edge; they are fully contained within the top face.
- attempt 3: There is one main plate that lies flat. It has a rectangular shape with a cutout along one long edge, giving it an L-like profile when viewed from above. The plate stands up slightly at its edges due to thickness. All three holes are on the top face of the single plate. They do not run into each other or off any edge; they are fully contained within the material.
- attempt 4: There is one main plate that lies flat. It has a rectangular shape with a cutout along one long edge, giving it an L-like profile when viewed from above. The plate stands up slightly at its edges due to thickness. All three holes are on the top face of the single plate. They do not run into each other or off any edge; they are fully contained within the material.

Model gpt-oss:20b: 12 LLM calls, 14867 in / 8098 out tokens, 595 s. Full record: log.jsonl.
