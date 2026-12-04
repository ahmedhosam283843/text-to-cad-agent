# CADAgent: a self-correcting text-to-CAD agent

Give it a written part spec and it produces a **parametric CadQuery model**, checks it, and exports **STEP + STL**.
It also logs every attempt.

**Core idea:** the LLM writes CAD code, and plain Python checks the result. The model never grades its own work.
Every check is measured on the actual B-rep or mesh (validity, bounding box, holes, patterns, wall thickness,
parametric rebuild). Failures go back to the model as a table of measured vs. expected values with targeted hints,
up to an attempt limit.

**Part-agnostic:** there is no built-in knowledge of any part type, in the code or in the prompts. The LLM turns
any spec into one generic structure (description, named dimensions, thickness, envelope, holes, material, mass
budget, load), and every check is derived from that structure alone.

```
parse_spec ──(complete)──> derive_checks ─> generate ─> execute ─> verify ─┬─> export
   │    ▲                                                ^                  │
   │    └── ask_human <── plan_assumptions               └──── repair <─────┘
   └──(incomplete)──────────────┘                          (fail, attempts left)
       all missing values asked at once; answers appended to the spec, parsed again (max 2 rounds)
```

| Node | LLM? | What it does |
|---|---|---|
| `parse_spec` | yes (JSON schema) | text (+ clarification answers) → generic `PartSpec`; deterministic clean-up; if the part carries a load, `engineering.py` raises a too-thin wall |
| `plan_assumptions` | yes + tool | all missing values at once, each with a default answer; gets a thickness table from `engineering.py` if there is a load |
| `ask_human` | no | LangGraph `interrupt()`: one free-text reply for all items; with `--auto` the defaults are used |
| `derive_checks` | no | acceptance tests from the generic spec (`checks.py`) |
| `generate` / `repair` | yes | CadQuery code under a fixed contract (`PARAMS`, `build(p)`, `result`), with provided `drill()` / `circle_points()` helpers for holes; the first repair edits the code; later ones ask for a fresh script given the best attempt's failures; stops early if nothing new comes back |
| `execute` | no | AST screen (imports limited to cadquery, math and numpy), then a **separate process** with a 60 s timeout; exports STEP/STL and metrics |
| `verify` | no | runs the checks, renders iso/front/side/top views with score and failing checks, keeps track of the best attempt |
| `export` | no | saves the passing or best attempt (code, STEP, STL, render) with `report.md` and `summary.json` |

## Setup (Windows, Python 3.11, `.venv`)

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -e .[dev]
# Local LLM: install Ollama from https://ollama.com/download, then
ollama pull qwen2.5-coder:7b   # writes the code
ollama pull qwen3:8b           # reads the spec (parse, clarifying questions); --spec-model "" to use one model
```

On a 6 GB GPU you can optionally set these to save memory: `OLLAMA_FLASH_ATTENTION=1`, `OLLAMA_KV_CACHE_TYPE=q8_0`.
The agent sets `num_ctx=8192`, a fixed seed, and `keep_alive` on every call.

## Run

```powershell
# one spec
.venv\Scripts\python scripts\run_agent.py specs\bracket.txt
.venv\Scripts\python scripts\run_agent.py specs\wheel_spacer.txt --auto
.venv\Scripts\python scripts\run_agent.py specs\sensor_bracket.txt          # asks clarifying questions
.venv\Scripts\python scripts\run_agent.py specs\sensor_bracket.txt --auto   # uses the engineering defaults
.venv\Scripts\python scripts\run_agent.py --text "Flange 100 mm OD, 10 mm thick, 4 x 8 mm holes on 80 mm PCD"

# options: --model qwen2.5-coder:7b  --spec-model qwen3:8b  --max-attempts 5  --seed 1

# evaluation: 3 specs x 5 seeds, attempt limit 5
.venv\Scripts\python scripts\evaluate.py --seeds 5
.venv\Scripts\python scripts\evaluate.py --report-only

# tests (no LLM needed): checker on reference models + mutants, and the full graph with a scripted LLM
.venv\Scripts\python -m pytest -q
```

## Output layout

```
runs/<timestamp>_<spec>/
  model.py  model.step  model.stl  render.png   # the passing (or best) attempt only
  report.md      # spec, clarifying Q&A, final parameters, check table, attempt history
  attempt_01/ attempt_02/ ...   # code.py  render.png  checks.md: one folder per attempt, to follow the progress
  log.jsonl      # full record, one line per step: parses, questions, every attempt's prompt/response/code/
                 # execution result/check results, tokens and durations
  summary.json   # status, attempts, pass@1, tokens, LLM time, wall time, settings
results/results.csv  results/summary.md   # aggregated evaluation
```

## Verification layer

| Check | How it's measured | Tolerance |
|---|---|---|
| valid_solid | exactly 1 solid, `isValid()`, closed shells, watertight `trimesh` mesh | hard |
| bbox | sorted bbox dims vs. the envelope(s) in the spec (orientation-independent); ambiguous specs list several | ±0.5 mm |
| holes | inward-facing cylindrical faces, merged by axis and radius (handles split half-cylinders); count per diameter; an extra opening is only allowed if its diameter is a stated dimension | Ø ±0.1 mm |
| through | hole length ≥ wall thickness; 360° angular coverage (catches holes breaking out of an edge) | hard |
| pattern_N | for each circular hole group: one common circle, equal angular spacing, circle diameter if given | ±0.5 mm, ±0.5° |
| wall | inward ray casting from 3000 surface samples, 1st percentile | ≥ min(t, 3 mm) |
| thickness | median of the same ray lengths = dominant wall thickness | t ±5 % |
| parametric | rebuild with the spec's thickness param + 1 mm: still valid, 1 solid, volume increases | hard |
| mass | volume × density, if the spec has a mass budget | ≤ budget |
| engineering | if the part carries a load: cantilever f₁ ≥ 100 Hz and SF ≥ 2 using the *measured* thickness | hard |

Each check is added only when the spec contains the information it needs.

The checker is tested before it is trusted. `tests/test_checker.py` checks that the hand-written reference models
pass every check, and that mutants fail the right check. The mutants are: radius used for diameter, a missing hole,
a hole breaking out of an edge, hard-coded (non-parametric) code, too-thin plate, two separate solids, wrong PCD,
PCD used as radius, uneven spacing, a blind hole, and an under-sized load-carrying bracket. A further test checks
a part type that appears nowhere else (the T-stand from the prompt example) from its generic spec alone.

## How missing information is handled

Nothing is hard-coded per part. Every number the agent uses must be traceable to the text: a stated length, half of one
(radius) or the sum of two different ones; units are converted only where written. A value that is not becomes an
open item; if it is still untraceable after the last round, it is left out instead of being built and checked. The open items are fixed by Python; the LLM only proposes one default
per item, and a default for a misread value must itself be a number of the spec. You answer all items in **one**
reply in your own words (Enter accepts every default; `--auto` always does). The answers are appended to the spec
text as a "Clarifications" section and the spec is parsed again. If something is still missing, a second, shorter
round asks only for that; after 2 rounds the agent goes on with defaults. Everything assumed is recorded in
`report.md`.

The only fixed engineering rules are generic: at least 3 mm of material around holes, and for any part that carries
a load, f₁ ≥ 100 Hz (sized with a 1.25 margin) and SF ≥ 2 at the stated g-load. If the clarified spec has a load,
lever arm and width, `engineering.py` raises the wall thickness to the thinnest standard gauge that meets these.

## Repo structure

```
src/cadagent/
  config.py llm.py graph.py
  schemas.py       # pydantic data types (generic PartSpec) + LangGraph AgentState
  engineering.py   # materials table, design criteria, cantilever stiffness/strength, gauge sizing
  checks.py        # derive_checks + run_checks (+ fix hints)
  prompts/         # parse_spec.md plan_assumptions.md codegen_system.md repair.md example_plate.py
  nodes/           # parse.py (parse + clarifying questions) loop.py (checks/generate/execute/verify/repair/export) common.py
  geometry/        # runner.py (subprocess sandbox) measure.py (metrics, holes, wall thickness) render.py
tests/             # reference_models/, test_checker.py, test_graph_offline.py
scripts/           # run_agent.py evaluate.py
```

## Known limitations

- The checks are only as good as the parsed spec: the envelope and hole list come from the LLM's reading of the
  text. Compare the `parse_spec` entries in `log.jsonl` with the spec when a result looks wrong.
- There is no volume check (it would need a formula per part type). Wrong thickness is caught by the `thickness`
  check, missing material mostly by `bbox`/`holes`, but extra or missing material inside the envelope can go unnoticed.
- Hole *positions* are not checked, only count, size, completeness and circular patterns.
- The AST screen is a guard rail, not a real security sandbox. Run untrusted models in a container.
- Wall thickness from ray casting is approximate near sharp edges, so the check uses the 1st percentile.
