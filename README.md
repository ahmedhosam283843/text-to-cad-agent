# CADAgent: a self-correcting text-to-CAD agent

Give it a written part spec. It returns a **parametric CadQuery model** that has been measured and checked,
exported as **STEP + STL**, with a render and a full log of every attempt.

> *"Wheel spacer: disc 150 mm diameter, 20 mm thick, center bore 65 mm diameter, 5 bolt holes each 15 mm diameter."*
> → asks for the missing bolt circle → writes the code → measures the solid → repairs until every check passes.

**The model proposes, Python judges.** A local LLM reads the spec and writes CAD code; plain Python measures the
solid it builds (validity, size, holes, patterns, wall thickness, parametric rebuild, load capacity). The LLM never
grades its own work.

**Part-agnostic.** Nothing in the code or prompts knows about brackets, spacers or any other part type. Every spec
becomes one generic structure (shape description, named dimensions, thickness, overall size, holes, material, mass
budget, load), and every check is derived from that structure alone.

## Pipeline

![CADAgent pipeline](docs/pipeline.png)

<sub>Drawn by [docs/make_pipeline_diagram.py](docs/make_pipeline_diagram.py).</sub>

| Node | LLM | What it does |
|---|---|---|
| `parse_spec` | spec model | text (+ answers) → `PartSpec` (JSON schema); Python cleans it and checks that every value comes from the text |
| `plan_assumptions` | spec model | Python fixes the list of open items; the model proposes one default per item; gets a thickness table if there is a load |
| `ask_human` | – | LangGraph `interrupt()`: one reply for all items; `--auto` takes the defaults |
| `derive_checks` | – | acceptance tests from the generic spec ([checks.py](src/cadagent/checks.py)) |
| `generate` / `repair` | code model | script under a fixed contract (`PARAMS`, `build(p)`, `result`) with `drill()` / `circle_points()` for holes |
| `execute` | – | AST screen (only cadquery, math, numpy), then a separate process with a 60 s timeout |
| `verify` | – | runs the checks, renders iso/front/side/top views, tracks the best attempt |
| `critique` (optional) | vision model | describes the iso view of a failed attempt in plain words, as a hint for `repair` (see below) |
| `export` | – | saves the passing or best attempt with `report.md` and `summary.json` |

## Running it

### 1. Install (Windows, Python 3.11; once)

```powershell
git clone https://github.com/ahmedhosam283843/text-to-cad-agent.git
cd text-to-cad-agent
python -m venv .venv
.venv\Scripts\python -m pip install -e .
```

Install [Ollama](https://ollama.com/download), make sure it is running (tray icon, or `ollama serve`), then pull
the two models:

```powershell
ollama pull qwen2.5-coder:7b   # writes the CadQuery code
ollama pull qwen3:8b           # reads the spec and plans the questions
ollama pull gemma4:e2b         # optional: the vision critic
```

On a 6 GB GPU, set `OLLAMA_FLASH_ATTENTION=1` and `OLLAMA_KV_CACHE_TYPE=q8_0` before starting Ollama to save memory.

### 2. Run one spec

```powershell
.venv\Scripts\python scripts\run_agent.py specs\wheel_spacer.txt
```

1. The spec is parsed. If values are missing (e.g. the bolt circle), the agent prints the open items, each with a
   suggested default.
2. Answer all of them in **one line** of free text, e.g. `bolt circle 114.3 mm, material aluminium`, or press
   **Enter** to accept the defaults. The answers are added to the spec and it is parsed again (at most 2 rounds).
3. The agent then generates, runs, checks and repairs the model on its own (up to `--max-attempts`) and prints the
   check results of each attempt and the folder it saved everything to.

Other ways to run:

```powershell
.venv\Scripts\python scripts\run_agent.py specs\bracket.txt --auto      # no questions: take the defaults
.venv\Scripts\python scripts\run_agent.py --text "Flange 100 mm OD, 10 mm thick, 4 x 8 mm holes on 80 mm PCD"
```

| Option | Default | Meaning |
|---|---|---|
| `--auto` | off | accept the suggested defaults instead of asking |
| `--model` | `qwen2.5-coder:7b` | model that writes and repairs the code |
| `--spec-model` | `qwen3:8b` | model that reads the spec; `""` uses `--model` for everything |
| `--max-attempts` | 5 | generate + repair attempts before stopping |
| `--seed` | 0 | sampling seed, for repeatable runs |
| `--vision-model` | off | vision model for the `critique` node, e.g. `gemma4:e2b` |
| `--think` | model default (spec model off) | reasoning of the code and spec models: `true`/`false`, or `low`/`medium`/`high` for gpt-oss |

Open `runs\<timestamp>_<spec>\render.png` for the views and `report.md` for the checks; `model.step` opens in any
CAD program.

### 3. Run the evaluation

```powershell
.venv\Scripts\python scripts\evaluate.py --seeds 5   # every spec x 5 seeds, --auto; about 2 h on a 6 GB GPU
.venv\Scripts\python scripts\evaluate.py --report-only   # rebuild the summary from the CSV
```

It writes `results/results.csv` and `results/summary.md`: success rate, first-try success, attempts, tokens, time,
hosted-equivalent cost and a failure taxonomy.

### Vision critic (optional)

```powershell
.venv\Scripts\python scripts\run_agent.py specs\bracket.txt --vision-model gemma4:e2b
```

The checks measure numbers ("bbox 120 × 40 × 5, expected 120 × 40 × 80") but cannot say *why* a part is wrong. With
`--vision-model`, every attempt that fails goes through `critique` before `repair`: the vision model gets one iso
view of the part (no title, no spec) and describes in JSON what it sees: which pieces lie flat or stand up and where
they touch, and where the holes are ("a central cutout with irregular lobes" = bolt holes running into the bore).
Repair, which has the spec, gets this description as a hint and does the comparing. It is also written to
`attempt_NN/checks.md` and `report.md`. The critic never decides pass or fail, and if it errors the run simply
continues without it.

Why blind: a 2B model shown the spec or the failed measurements repeats them back (and invents more, like "8 holes
instead of 4"); shown the four-view grid, it takes each view for a separate object. One view and no spec made it
actually look.

[Gemma 4 E2B](https://ollama.com/library/gemma4) (4.6 GB) is the default suggestion because it is small enough for a
6 GB GPU; any Ollama model that reads images works (`qwen3.5:4b`, `qwen3-vl:4b`, ...). The GPU cannot hold the code
model and the critic at once, so each critique also costs a model swap.

## What a run produces

```
runs/<timestamp>_<spec>/
  model.py  model.step  model.stl  render.png    the passing (or best) attempt
  report.md       spec, questions and answers, final parameters, check table, attempt history
  summary.json    status, attempts, pass@1, tokens, LLM time, wall time, settings
  attempt_NN/     code.py, render.png, checks.md for every attempt
  log.jsonl       every prompt, response, parse, execution result and check, with tokens and durations
```

## Verification layer

| Check | How it is measured | Pass if |
|---|---|---|
| valid_solid | one solid, `isValid()`, closed shells, watertight mesh | hard |
| bbox | sorted bounding-box dimensions vs. the spec's envelope(s) | ±0.5 mm |
| holes | inward cylindrical faces merged by axis and radius; count per diameter | Ø ±0.1 mm |
| through | hole length ≥ wall thickness, full 360° (catches holes breaking out of an edge) | hard |
| pattern_N | circular groups: common circle, equal spacing, circle diameter if given | ±0.5 mm, ±0.5° |
| wall | ray casting from 3000 surface points, 1st percentile | ≥ min(t, 3 mm) |
| thickness | median of the same rays | t ±5 % |
| parametric | rebuild with thickness + 1 mm: still one valid solid, more volume | hard |
| mass | volume × density, if there is a mass budget | ≤ budget |
| engineering | if the part carries a load: cantilever f₁ and safety factor at the measured thickness | f₁ ≥ 100 Hz, SF ≥ 2 |

A check is added only when the spec contains what it needs. Each failure goes back to the model as *measured vs.
expected* with a targeted hint (e.g. "found Ø3 = half of Ø6: you passed a radius where a diameter is expected").

## How missing or invented information is handled

- **Every number must come from the text.** A value the parser uses must be a length in the spec or the answers, half
  of one (a radius) or the sum of two (an overall size). Otherwise it becomes a question; if it is still untraceable
  after the last round, it is left out instead of being built and checked. Materials, mass budgets and loads that the
  text never mentions are dropped.
- **Python decides what is asked.** The open items come from the parse; the LLM only proposes a default for each.
  All items are asked at once, answered in one free-text reply, appended to the spec, and the spec is parsed again
  (at most 2 rounds).
- **Generic engineering rules only:** at least 3 mm of material around holes; a part that carries a load needs
  f₁ ≥ 100 Hz and SF ≥ 2, and [engineering.py](src/cadagent/engineering.py) raises a too-thin wall to the
  thinnest standard gauge that meets both.

## Results

Three specs × 5 seeds, attempt limit 5, `--auto`, all local on a 6 GB GPU:

| Setup | Bracket | Wheel spacer | Sensor bracket | All |
|---|---|---|---|---|
| Baseline: qwen2.5-coder:7b for everything | 0/5 | 0/5 | 0/5 | **0%** |
| Current: qwen3:8b reads the spec, qwen2.5-coder:7b writes the code | 0/5 | 5/5 | 0/5 | **33%** |

- **Holes are no longer the main problem.** In the baseline, 58% of failed attempts were hole mistakes; the
  `drill()` / `circle_points()` helpers and diameter-aware repair hints fixed the wheel spacer (2.2 attempts on
  average, 2 of 5 on the first try).
- **What still fails is spatial.** The 7B code model often lays a bent part out flat (the L bracket as a
  120 × 40 × 5 mm plate) or makes the loaded wall too thin.
- **The pipeline is not the bottleneck.** With a frontier model answering the same prompts, all three specs passed
  every check on the first attempt.

Per-spec numbers, failure modes and every run: [results/summary.md](results/summary.md), [runs/](runs/).

## Repo structure

```
src/cadagent/
  graph.py         LangGraph wiring and run_spec()
  config.py llm.py settings and the Ollama wrapper (tokens and timing on every call)
  schemas.py       PartSpec, checks, attempt records, graph state
  engineering.py   materials, cantilever stiffness and strength, thickness sizing
  checks.py        derive_checks + run_checks with fix hints
  nodes/           parse.py (spec + questions), loop.py (generate → export), common.py
  geometry/        runner.py (sandbox + drill helpers), measure.py, render.py
  prompts/         parse_spec, plan_assumptions, codegen_system, repair, worked example
scripts/           run_agent.py, evaluate.py
specs/             bracket.txt, wheel_spacer.txt, sensor_bracket.txt
```

[GUIDE.md](GUIDE.md) explains every node, check and file in detail.

## Known limitations

- The checks are only as good as the parse: size and holes come from the LLM's reading of the text. When a result
  looks wrong, compare the `parse_spec` entry in `log.jsonl` with the spec.
- No volume check (it would need a formula per part type), so extra or missing material inside the envelope can go
  unnoticed. Hole *positions* are not checked, only count, size, completeness and circular patterns.
- The AST screen is a guard rail, not a security sandbox. Run untrusted models in a container.
