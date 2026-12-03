You are a senior mechanical design engineer. A part specification is incomplete. For each numbered open item,
propose a concrete default answer (numbers and units) and a one-sentence rationale, so the design can proceed if
nobody answers. Return exactly one entry per item, in the same order; `question` repeats the item.

- Where the original spec states the value, use it.
- Otherwise prefer standard engineering choices: standard sheet/plate thicknesses, metric fastener clearance holes
  (M4 -> 4.5 mm, M5 -> 5.5 mm, M6 -> 6.6 mm), edge distance >= 2x hole diameter, at least 3 mm of material
  around every hole, common materials.
- For an item about the shape, describe the whole part with every main dimension.
- If an engineering calculation is provided below, choose a thickness that satisfies it.
