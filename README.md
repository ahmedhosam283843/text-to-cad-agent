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
       answers are appended to the spec text and it is parsed once more
```

| Node | LLM? | What it does |
|---|---|---|
| `parse_spec` | yes (JSON schema) | text (+ clarification answers) → generic `PartSpec`; deterministic clean-up; if the part carries a load, `engineering.py` raises a too-thin wall |
| `plan_assumptions` | yes + tool | ≤5 clarifying questions with default answers; gets a thickness table from `engineering.py` if there is a load |
| `ask_human` | no | LangGraph `interrupt()` for free-text answers; with `--auto` the default answers are used |
| `derive_checks` | no | acceptance tests from the generic spec (`checks.py`) |
| `generate` / `repair` | yes | CadQuery code under a fixed contract (`PARAMS`, `build(p)`, `result`) |
| `execute` | no | AST screen (imports limited to cadquery, math and numpy), then a **separate process** with a 60 s timeout; exports STEP/STL and metrics |
| `verify` | no | runs the checks, renders a PNG, keeps track of the best attempt |
| `export` | no | copies the passing or best attempt to `final/` and writes `summary.json` |

## Setup (Windows, Python 3.11, `.venv`)

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -e .[dev]
# Local LLM: install Ollama from https://ollama.com/download, then
ollama pull qwen2.5-coder:7b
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

# options: --model qwen3.5:4b  --max-attempts 5  --seed 1  --provider anthropic (hosted baseline)

# evaluation: 3 specs x 5 seeds, attempt limit 5
.venv\Scripts\python scripts\evaluate.py --seeds 5
.venv\Scripts\python scripts\evaluate.py --report-only

# tests (no LLM needed): checker on reference models + mutants, and the full graph with a scripted LLM
.venv\Scripts\python -m pytest -q
```

## Output layout

```
runs/<timestamp>_<spec>/
  spec.txt  config.json  parsed_spec.json  [parsed_spec_clarified.json]  final_spec.json  assumptions.md  checks.json
  attempt_01/ prompt.txt llm_response.txt code.py result.json report.json render.png
              (stdout.txt / stderr.txt only when non-empty)
  attempt_02/ ...
  final/      model.step  model.stl  render.png  code.py  report.md   # models of the passing/best attempt only
  events.jsonl   # one line per node: inputs/outputs, tokens, durations
  summary.json   # status, attempts, pass@1, tokens, LLM time, wall time
results/results.csv  results/summary.md   # aggregated evaluation
```

## Verification layer

| Check | How it's measured | Tolerance |
|---|---|---|
| valid_solid | exactly 1 solid, `isValid()`, closed shells, watertight `trimesh` mesh | hard |
| bbox | sorted bbox dims vs. the envelope(s) in the spec (orientation-independent); ambiguous specs list several | ±0.5 mm |
| holes | inward-facing cylindrical faces, merged by axis and radius (handles split half-cylinders); count per diameter | Ø ±0.1 mm |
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

Nothing is hard-coded per part. When the parsed spec has `missing_info` or low completeness, the LLM writes up to
5 questions, each with a concrete default answer. You answer them in your own words, or `--auto` takes the
defaults. The Q&A is appended to the spec text as a "Clarifications" section and parsed again. Everything assumed
is recorded in `assumptions.md`.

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
  prompts/         # parse_spec.md plan_assumptions.md codegen_system.md cheatsheet.md repair.md example_plate.py
  nodes/           # parse.py assume.py loop.py (checks/generate/execute/verify/repair/export) common.py
  geometry/        # runner.py (subprocess sandbox) measure.py (metrics, holes, wall thickness) render.py
tests/             # reference_models/, test_checker.py, test_graph_offline.py
scripts/           # run_agent.py evaluate.py
```

## Known limitations

- The checks are only as good as the parsed spec: the envelope and hole list come from the LLM's reading of the
  text. Compare `parsed_spec.json` with the spec when a result looks wrong.
- There is no volume check (it would need a formula per part type). Wrong thickness is caught by the `thickness`
  check, missing material mostly by `bbox`/`holes`, but extra or missing material inside the envelope can go unnoticed.
- Hole *positions* are not checked, only count, size, completeness and circular patterns.
- The AST screen is a guard rail, not a real security sandbox. Run untrusted models in a container.
- Wall thickness from ray casting is approximate near sharp edges, so the check uses the 1st percentile.
