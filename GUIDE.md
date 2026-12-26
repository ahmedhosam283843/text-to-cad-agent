# CADAgent guide: how everything works, file by file

This guide explains the whole project. For a short overview, see [README.md](README.md).

**Contents**

1. [What the project does](#1-what-the-project-does)
2. [Words you need](#2-words-you-need)
3. [How the agent works](#3-how-the-agent-works)
4. [How the three test specs flow through it](#4-how-the-three-test-specs-flow-through-it)
5. [The checks](#5-the-checks)
6. [File by file](#6-file-by-file)
7. [What a run saves](#7-what-a-run-saves)
8. [How to run it](#8-how-to-run-it)
9. [How to change things](#9-how-to-change-things)
10. [Status and limits](#10-status-and-limits)

---

## 1. What the project does

The input is a written description of a mechanical part, for example:

> Wheel spacer: disc 150 mm diameter, 20 mm thick, center bore 65 mm diameter, 5 bolt holes each 15 mm diameter.

The output is a 3D CAD model (STEP and STL files), plus a log of every attempt.

A small language model writes Python code that builds the part. Ordinary Python then **measures** the resulting solid and compares it with the specification. If something is wrong, the model gets the measurements and tries again, up to 5 attempts.

Two design rules:

- **The LLM proposes, Python judges.** The model never decides whether its own work is correct.
- **No built-in part knowledge.** Neither the code nor the prompts know about brackets, spacers or any other part type. Every spec is described in the same generic way, and every check works for any part.

## 2. Words you need

| Term | Meaning |
|---|---|
| CadQuery | A Python library that builds 3D CAD models from code |
| OpenCASCADE (OCP) | The geometry engine underneath CadQuery |
| Solid | A closed 3D body with a volume |
| B-rep | The exact description of a solid by its faces and edges |
| STEP | CAD file format that keeps exact geometry |
| STL | File format that approximates surfaces with triangles |
| Watertight | A triangle mesh with no gaps |
| Bounding box / envelope | The smallest axis-aligned box around the part |
| PCD | Pitch circle diameter: the circle on which the centres of a ring of holes lie |
| Ligament | The material left between a hole and an edge or another hole |
| Parametric | Dimensions are named values; change one and the model rebuilds |
| LangGraph | Library that runs a workflow as a graph of steps with shared state |
| Ollama | Program that runs language models locally |
| Safety factor (SF) | Material yield strength divided by the actual stress |
| f1 | First natural frequency; higher means stiffer and less prone to vibration |

## 3. How the agent works

```
text spec
   |
parse_spec --- complete -----------------------------+
   |   ^                                              |
   |   +-- ask_human <-- plan_assumptions             v
   +-- incomplete ----------^                   derive_checks
                                                      v
                 generate --> execute --> verify -- pass, or no attempts left --> export
                                ^           | fail
                                +- repair --+
                                     ^      | fail, with --vision-model
                                     +-- critique
```

Each box is a **node**. Nodes share one **state**: the spec, the code, the latest report, the attempt number and the history.

| # | Node | Uses LLM | Does |
|---|---|---|---|
| 1 | `parse_spec` | yes | text → generic structured spec (`PartSpec`) |
| 2 | `plan_assumptions` | yes | lists all missing values at once, each with a default answer |
| 3 | `ask_human` | no | collects answers, then sends the spec back to step 1 |
| 4 | `derive_checks` | no | builds the acceptance tests |
| 5 | `generate` | yes | writes CadQuery code |
| 6 | `execute` | no | runs the code safely and measures the part |
| 7 | `verify` | no | grades the measurements |
| 8 | `repair` | yes | rewrites the code using the feedback |
| 8a | `critique` (optional) | yes, a vision model | describes the iso view of a failed attempt; the description is a hint for repair |
| 9 | `export` | no | saves the final model and summary |

### The generic spec (`PartSpec`)

Every part, whatever it is, is described with the same fields:

| Field | Example (wheel spacer) |
|---|---|
| `name`, `description` | "wheel spacer", "flat disc with a centre bore and a ring of bolt holes" |
| `params` | `od` 150, `thickness` 20, `bore_d` 65, `bolt_d` 15 |
| `thickness_param` | `thickness` (which param is the wall/plate thickness) |
| `envelopes` | `[[150, 150, 20]]` (several only if the text is ambiguous) |
| `holes` | 1 × Ø65 single; 5 × Ø15 circular, PCD unknown |
| `material`, `mass_budget_g` | only if given |
| `load` | mass, g-load, lever arm, load-carrying width; only if the part carries something |
| `missing_info`, `assumptions`, `completeness` | what is unknown, what was assumed, how complete it is |

### 1. parse_spec

- The model must answer in this fixed JSON structure. If that fails, it is tried a second time.
- Python cleans the result: parameter names become snake_case, duplicates are dropped, an invalid `thickness_param` is cleared, and envelopes are sorted.
- The spec is **incomplete** if `missing_info` is not empty, completeness is below 0.5, or there are no parameters.
- **Traceability rule** (Python, not the prompt): every number the agent builds or checks against must follow from a number in the text, or in the answers once there are any. Allowed: a length of the text, half of one (a radius) or the sum of two different ones (an overall size). A unit is converted only when it is written ("12 cm" is 120 mm); masses (g, kg) are kept apart, so "1 kg" never makes 10 mm or 1000 mm, and a parameter in kg or g is looked up among the masses. Number words ("two holes") count only as themselves.
  - While a question round is left, a value that breaks the rule becomes an open item ("the parser read 4 mm, which is not in the text" or "not stated; the parser guessed 100 mm").
  - In the last parse (no round left), it is **left out**: no check is built on it and the code model never sees it. The note goes to `report.md` only.
  - A material, mass budget or carried mass the text never mentions is dropped.
- The wall thickness of a part that carries a load is an open item in the first parse if it is not given; after the questions the engineering tool sizes it.
- A hole circle that cannot fit inside the part with 3 mm of material around the holes (circle + hole diameter + 6 mm larger than the part) is a misread value: it is dropped and asked about instead. A circular hole pattern without a circle diameter is asked about too.
- On later passes (after the questions), a part that carries a load goes through the **engineering tool**. If the wall is too thin for the load, it is raised to the thinnest standard thickness that passes, and this is recorded as an assumption.

### 2. plan_assumptions

- The model sees the spec, what's missing, and, if a load is known, a table from the engineering tool showing the thickness needed for several lever arms and widths.
- The items are fixed by Python: exactly the parser's open items (up to 10), in order. The model only proposes one default per item; it cannot add, drop or reword items. An item it skips is still asked, with the parser's own guess or "a standard engineering value" as the default.
- For an item about a **misread** value (a parameter the parser calls stated, but the text does not contain), the default is kept only if its number is in the spec text; an invented one is replaced by "leave this value out". So a wrong reading cannot be turned into a confident default.
- The questions are logged and end up, with the answers, in `report.md`.

### 3. ask_human

- Interactive: the workflow pauses and shows **all** open items with their defaults at once. You give **one** answer
  in your own words (for example "1: 120 mm, 3: steel"), or press Enter to accept every default.
- `--auto`: all defaults are used.
- The round (items, defaults, your answer) is added to the spec text as a "Clarifications" section, and the spec goes
  back to `parse_spec`. If the new parse is still incomplete, a second round asks only for what is still missing.
  After `max_clarify_rounds` (2) rounds the agent continues with what it has.
- This node contains no LLM call, because LangGraph re-runs a paused node from its start when it resumes.

### 4. derive_checks

Turns the spec into tests (see [section 5](#5-the-checks)). Each test is added only if the spec has the information it needs.

### 5. generate

The model receives the code rules, a CadQuery cheat sheet, one worked example (a T-shaped stand, not a test part), the spec and the tests. Holes are made with two provided helpers (no import needed): `drill(body, d, points, axis)` cuts through holes of diameter d through the whole part along an axis; a hole that misses the material is skipped and reported to the repair with the part's real extent, so the part is still built, checked and rendered; `circle_points(pcd, n)` gives n points on a circle. Hole mistakes were 58% of the failed attempts in the first evaluation. Its code must follow this contract:

```python
import cadquery as cq
PARAMS = {"od": 150.0, "thickness": 20.0}   # every dimension, by name
def build(p: dict = PARAMS) -> cq.Workplane:
    ...                                      # uses only values from p
result = build()
```

### 6. execute

1. **Screening without running:** the code must parse, may import only `cadquery`, `math` and `numpy`, may not call things like `open` or `eval`, and must contain the contract names.
2. **Running in a separate process** with a 60 s limit, so a crash in the geometry engine cannot stop the agent.
3. The part is measured and exported, then rebuilt once with the thickness parameter increased by 1 mm.

Two small fixes are applied to every script as soon as it comes back from the model (so the repeat check sees the fixed code), both checked with the Python parser, not done by the prompt:
- Whole-number values in `PARAMS` are written as integers (`5.0` → `5`), so counts work in `range()`.
- If the code does not parse because a name was split by a space (`V LW = ...`), the name is joined everywhere (`VLW`). The fix is kept only if the code then parses.

In the runner, `range()` also accepts a whole-number float (`range(0, 360, 360 / 5)`); a fractional one still raises the usual error.

Failures are labelled by type: `syntax`, `forbidden`, `contract`, `api`, `kernel`, `no_result`, `runtime`, `timeout` or `crash`.

### 7. verify

Runs every test and records pass or fail with measured and expected values. The **score** is the share of hard tests passed; code that did not run scores 0. The best-scoring attempt is remembered. A PNG is saved with four views (iso, front, side, top) at one scale; its title gives the attempt, the score, the failing checks and the measured size.

### 8. repair

In the first evaluation, 35 of 65 attempts re-ran code identical to an earlier attempt, and no repair beat the first attempt: the 7B model mostly copies the code it is shown. A fresh script written with the list of failures works better. So repair works like this:

1. **Edit (first repair only).** The model gets the spec, its code, only the checks that fail (measured vs expected) plus the names of those that pass, targeted hints, and one line per earlier attempt.
2. **Rewrite (every later repair, or when the edit is a copy).** The model is asked for a new script **without** being shown any old code. It gets the generation prompt, the failures of the **best attempt so far** (not of a worse later one), a different seed (same temperature: hotter sampling gave more simple Python errors).
3. **Stop.** If the new script is identical to one already run (comments and blank lines ignored), the run ends (`stop_reason: "no new code"`). Running the same code again would only give the same result.

### 8a. critique (optional)

Only runs with `--vision-model` (for example `gemma4:e2b`), and only for attempts that ran but failed. It renders the iso view alone (`attempt_NN/iso.png`, no title or labels) and asks the vision model to describe it, without showing it the spec (prompt: [vision_critic.md](src/cadagent/prompts/vision_critic.md)). The answer is JSON (`Critique`: `pieces` = each plate/disc/block, flat or upright, and where it touches the others; `holes` = which piece each hole is on, and whether one runs into another hole or an edge). The checks say *what* is wrong in numbers; the description gives the shape in words. Repair gets it as a hint marked "can be wrong, compare it with the spec", for the attempt it describes (also when repair starts from an earlier best attempt). It is written to `attempt_NN/checks.md` and `report.md`. The critic never changes pass or fail, and if the call fails the run continues without it.

The first version showed the model the four-view render, the spec and the failed measurements and asked for differences. Gemma 4 E2B then mostly repeated the measurements back and invented problems ("8 holes instead of 4"); without the spec but with all four views, it described each view as a separate object. One view and no spec is the version that actually looks: on saved renders it caught bolt holes running into the bore, a missing bolt circle and missing holes, but still misreads how two plates are joined.

### 9. export

| Status | Meaning |
|---|---|
| `success` | all hard tests passed |
| `partial` | attempts used up, or no new code came back; the best attempt is exported |
| `failed` | no attempt produced anything that scored above 0 |

The best attempt is saved at the top of the run folder: `model.py`, `model.step`, `model.stl` and `render.png`. Each `attempt_NN/` folder keeps its `code.py`, `render.png` and `checks.md` to show the progress; the full record of every step is in `log.jsonl`.

## 4. How the three test specs flow through it

The agent treats these exactly like any other spec. This is what a good run looks like.

**Bracket ([specs/bracket.txt](specs/bracket.txt)).** Everything is given, so it goes straight to the checks. "Legs 80 × 40" can be measured to either side of the plate, so a good parse lists two envelopes (80 × 40 × 40 and 80 × 45 × 40), and either passes. The two "holes in each leg" become two hole groups of 2 × Ø6.

**Wheel spacer ([specs/wheel_spacer.txt](specs/wheel_spacer.txt)).** The bolt circle diameter is missing, so the model asks for it and proposes a default. After the answer, the PCD is part of the spec, and the pattern check enforces it.

**Sensor bracket ([specs/sensor_bracket.txt](specs/sensor_bracket.txt)).** Almost nothing is given except a 1 kg load. The model gets the engineering table and asks about shape, footprint, stand-off, fastening and material, proposing defaults for each. After the answers, the engineering tool makes sure the wall is thick enough, and the checks include mass (if a budget was given) and load capacity.

## 5. The checks

A **hard** check can fail an attempt. All current checks are hard.

| Check | Added when the spec has | How it's measured | Pass condition |
|---|---|---|---|
| `valid_solid` | always | solid count, validity, closed surfaces, watertight mesh | exactly one valid closed solid |
| `parametric` | always | rebuild with the thickness param + 1 mm (or the first param, if there's no thickness) | valid, one solid, volume grows (or changes) |
| `bbox` | an envelope | box sizes sorted, so orientation doesn't matter | matches one envelope within 0.5 mm |
| `holes` | holes | cylindrical faces whose normals point inward | right count per diameter (±0.1 mm), no extra holes (an opening of a stated size, such as a bore the parser gave only as a dimension, is allowed) |
| `through` | through holes | hole length and angle covered | a full circle, and at least the wall thickness long |
| `pattern_N` | a circular group of ≥ 3 holes with a unique diameter | spread of radii, angular gaps, circle diameter | one circle (±0.5 mm), equal spacing (±0.5°), PCD (±0.5 mm) if given |
| `wall` | a thickness | rays cast inward from 3000 surface points; 1st percentile | at least min(thickness, 3 mm) × 0.95 |
| `thickness` | a thickness | median of the same rays (the dominant wall) | within 5% of the thickness |
| `mass` | a mass budget | volume × density | at most the budget |
| `engineering` | a load with lever arm and width | beam formula with the measured thickness | f1 ≥ 100 Hz and SF ≥ 2 |

Hints sent back to the model include, for example, "found a hole of diameter 3 = half of 6: you passed a RADIUS where hole() expects a DIAMETER".

## 6. File by file

```
CADAgent/
├── GUIDE.md, README.md, pyproject.toml, .gitignore
├── specs/                 input texts
├── src/cadagent/
│   ├── graph.py config.py schemas.py llm.py
│   ├── engineering.py checks.py
│   ├── nodes/             workflow steps
│   ├── geometry/          running and measuring CAD code
│   └── prompts/           text sent to the LLM
├── scripts/               command-line tools
├── tests/                 tests that need no LLM
├── docs/                  README visuals
└── runs/ results/         evaluation runs and tables
```

### Project root

| File | Purpose |
|---|---|
| [README.md](README.md) | Overview, results, quick start |
| `GUIDE.md` | This document |
| [docs/](docs/) | The README visuals: `pipeline.svg`, and `demo.gif` / `results.gif` drawn from real runs by [make_visuals.py](docs/make_visuals.py) |
| [pyproject.toml](pyproject.toml) | Package name, Python version, dependencies, test settings |
| [.gitignore](.gitignore) | Keeps the virtual environment and caches out of Git |

### Core: `src/cadagent/`

**[graph.py](src/cadagent/graph.py)** connects the nodes.
- `build_graph()` defines the nodes, the order, the two decision points, and the loop from `ask_human` back to `parse_spec`.
- `run_spec()` is the main entry point: it creates the run folder, runs the graph, handles pauses for questions, and returns the summary.

**[config.py](src/cadagent/config.py)** holds all settings in `Settings`.

| Setting | Default |
|---|---|
| model that writes the code | `qwen2.5-coder:7b` |
| model that reads the spec (parse, questions) | `qwen3:8b`, thinking off (`spec_think`) |
| reasoning of the code model (`--think`, `CADAGENT_THINK`) | model default; `low`/`medium`/`high` for gpt-oss |
| vision model for `critique` | off (`""`); e.g. `gemma4:e2b` |
| num_ctx (model context length) | 8192 |
| temperature: parsing / code | 0.0 / 0.3 |
| max_attempts | 5 |
| exec_timeout_s | 60 |

**[schemas.py](src/cadagent/schemas.py)** defines the data passed around.

| Type | Contains |
|---|---|
| `Param`, `HoleGroup`, `LoadCase` | a named dimension; a set of equal holes; a carried load |
| `PartSpec` | the generic structured spec |
| `Question`, `AssumptionPlan` | clarifying questions and default answers |
| `Check`, `CheckResult`, `CheckReport` | a test, its outcome, all outcomes |
| `ExecResult` | what happened when the code ran |
| `LLMUsage` | tokens and time of one model call |
| `AttemptRecord` | short record of one attempt |
| `AgentState` | the shared state of the workflow |

**[llm.py](src/cadagent/llm.py)** is the only place that talks to a model.
- `preflight()` stops early with instructions if Ollama or the model is missing.
- `chat()` returns text; `structured()` returns data in a fixed format.
- `ScriptedLLM` is a fake model used by the tests.

**[engineering.py](src/cadagent/engineering.py)** does the hand calculations.
- `MATERIALS` holds stiffness, strength and density; `material_key()` and `density()` map free text such as "aluminium" to it.
- `F_MIN_HZ`, `SF_MIN` and `F_MARGIN` are the generic design criteria for anything that carries a load.
- `cantilever()` treats the part as a beam with the load at the end and returns stiffness, f1, stress and safety factor.
- `size_thickness()` picks the thinnest standard thickness that meets the criteria.
- `sizing_grid()` writes a small thickness table for the planning prompt.

**[checks.py](src/cadagent/checks.py)** is the judge.
- `derive_checks()` builds the tests from the generic spec.
- One `_check_...` function per test returns the result and a hint.
- `run_checks()` runs them all; a crashing test counts as failed.
- The tolerances are constants at the top.

### Workflow steps: `src/cadagent/nodes/`

**[common.py](src/cadagent/nodes/common.py)** has shared helpers: load prompts, extract the code block from a reply, fingerprint code to spot repeats, describe the spec for prompts (`spec_block`), create attempt folders, write JSON and log events.

**[parse.py](src/cadagent/nodes/parse.py)** contains `parse_spec`, the clean-up function `normalize_spec`, the load sizing `apply_load_sizing`, the rule that decides whether to ask questions, and the question round itself (`plan_assumptions`, `ask_human`).


**[loop.py](src/cadagent/nodes/loop.py)** contains the rest: `derive_checks`, `generate`, `ast_screen`, `execute`, `verify`, `critique`, `repair` and `export`.

### Geometry: `src/cadagent/geometry/`

**[runner.py](src/cadagent/geometry/runner.py)** runs in the separate process.
- `run()` executes the generated code and collects measurements or the error.
- `classify()` labels errors.
- `api_hints()` suggests real function names when the model invents one.
- `param_check()` rebuilds the part with the thickness parameter changed.

**[measure.py](src/cadagent/geometry/measure.py)** does all measuring.
- `find_holes()` finds inward-facing cylinders and merges the halves of a split hole.
- `circular_pattern()` analyses a ring of holes.
- `wall_thickness()` casts rays through the part (minimum, percentiles, median).
- `brep_metrics()` reports validity, size and volume.
- `measure()` combines these and exports STEP and STL.

**[render.py](src/cadagent/geometry/render.py)** draws iso, front, side and top views to a PNG. A small z-buffer shows only what the camera sees (no triangle lines, no sorting errors), and edges are drawn where the visible surface changes (sharp edges, outlines, holes).

### Prompts: `src/cadagent/prompts/`

None of these mention a specific part type.

| File | Used by | Content |
|---|---|---|
| [parse_spec.md](src/cadagent/prompts/parse_spec.md) | parse_spec | how to fill the generic spec without inventing values |
| [plan_assumptions.md](src/cadagent/prompts/plan_assumptions.md) | plan_assumptions | how to ask questions and choose standard engineering defaults |
| [codegen_system.md](src/cadagent/prompts/codegen_system.md) | generate, repair | the code contract |
| [example_plate.py](src/cadagent/prompts/example_plate.py) | generate, repair | a worked example (T-shaped stand) |
| [repair.md](src/cadagent/prompts/repair.md) | repair | template for the failure feedback |
| [vision_critic.md](src/cadagent/prompts/vision_critic.md) | critique | what the vision model describes in the iso view |

### Command-line tools: `scripts/`

**[run_agent.py](scripts/run_agent.py)** runs one spec and asks the clarifying questions in the terminal (free-text answers).

**[evaluate.py](scripts/evaluate.py)** runs several specs, seeds and models in automatic mode. It writes `results/results.csv` and `results/summary.md` with success on the first try (pass@1), success within the limit (pass@N), attempts, tokens, time, the hosted-API-equivalent cost and a count of failure types. New runs are **appended** to the CSV, so delete or rename it before a fresh evaluation.

### Inputs: `specs/`

[bracket.txt](specs/bracket.txt), [wheel_spacer.txt](specs/wheel_spacer.txt) and [sensor_bracket.txt](specs/sensor_bracket.txt) are the three task specs.

### Tests: `tests/`

| File | Purpose |
|---|---|
| [conftest.py](tests/conftest.py) | hand-written generic specs for the three parts (what a correct parse looks like) |
| [reference_models/](tests/reference_models/) | correct hand-written models of the three parts |
| [test_checker.py](tests/test_checker.py) | correct models pass; 12 broken versions fail the right check; an unseen part type (the T-stand) is checked; the beam numbers are verified |
| [test_graph_offline.py](tests/test_graph_offline.py) | the whole workflow with the fake model: repair, rewrite and early stop, questions and re-parse, auto defaults, load sizing; the traceability rule, misread defaults, hole-circle checks and the two code fixes |

The three reference models exist only in the tests; the agent never sees them.

## 7. What a run saves

```
runs/<date>_<time>_<spec>/
├── model.py        code of the passing (or best) attempt
├── model.step      CAD model
├── model.stl       mesh
├── render.png      picture
├── report.md       spec, questions and answers, final parameters, check table, attempt history
├── attempt_01/     code.py, render.png, checks.md   (one folder per attempt, to follow the progress)
├── attempt_02/     ...
├── log.jsonl       full record, one line per step
└── summary.json    status, attempts, tokens, time, settings
```

`log.jsonl` holds everything else: every parse (input, raw model output, cleaned spec), the questions and the
engineering table, the checks, and for every attempt the prompt and the model's answer, the execution result and
the check results.

**To investigate a failure:** open `report.md`, then the attempt folders (`render.png` and `checks.md` side by side show what changed from attempt to attempt), then `log.jsonl` for the prompts and answers. If the report looks wrong, compare the `parse_spec` entry with the spec text: the checks are only as good as the parse.

## 8. How to run it

Run these from the project folder in PowerShell.

```powershell
.venv\Scripts\python -m pip install -e .[dev]

# install Ollama from https://ollama.com/download, then:
ollama pull qwen2.5-coder:7b
ollama pull qwen3:8b

.venv\Scripts\python scripts\run_agent.py specs\bracket.txt
.venv\Scripts\python scripts\run_agent.py specs\sensor_bracket.txt          # asks questions
.venv\Scripts\python scripts\run_agent.py specs\sensor_bracket.txt --auto   # uses defaults
.venv\Scripts\python scripts\run_agent.py --text "Flange 100 mm OD, 10 mm thick, 4 x 8 mm holes on 80 mm PCD"
.venv\Scripts\python scripts\evaluate.py --seeds 5
.venv\Scripts\python -m pytest -q                                           # no LLM needed
```

At the questions, answer all open items in one line (for example `bolt circle 114.3 mm, material aluminium`) or press Enter to accept the defaults. On a 6 GB GPU, set `OLLAMA_FLASH_ATTENTION=1` and `OLLAMA_KV_CACHE_TYPE=q8_0` before starting Ollama to save memory.

| Option | Default | Meaning |
|---|---|---|
| `--auto` | off | accept the suggested defaults instead of asking |
| `--model` (`--models` in evaluate.py) | `qwen2.5-coder:7b` | model that writes and repairs the code |
| `--spec-model` | `qwen3:8b` | model that reads the spec; `""` uses the code model for everything |
| `--vision-model` | off | vision model for the `critique` node, e.g. `gemma4:e2b` |
| `--think` | model default | reasoning of the code model: `true`/`false`, or `low`/`medium`/`high` for gpt-oss |
| `--max-attempts` | 5 | generate + repair attempts before stopping |
| `--seed` (`--seeds N` in evaluate.py) | 0 | sampling seed, for repeatable runs |

### Bigger models on Google Colab

The results in the README come from `gpt-oss:20b` (spec and code, `--think low`) and `qwen3.5:9b` (critic) on a Colab T4 with 16 GB. Choose a T4 runtime, then run these cells:

```python
# 1. Ollama
!apt-get -qq install -y zstd pciutils lshw > /dev/null
!curl -fsSL https://ollama.com/install.sh | sh
import subprocess, time
subprocess.Popen(["ollama", "serve"], stdout=open("/content/ollama.log", "w"), stderr=subprocess.STDOUT)
time.sleep(5)
!ollama pull gpt-oss:20b
!ollama pull qwen3.5:9b
```

```python
# 2. The project, in its own Python 3.12
%cd /content
!git clone https://github.com/ahmedhosam283843/text-to-cad-agent.git
%cd /content/text-to-cad-agent
!pip -q install uv && uv venv -q -p 3.12 .venv && uv pip install -q -p .venv -e .
```

```python
# 3. The evaluation. New rows are appended, so move the published CSV away first
!mv results/results.csv results/published.csv
!.venv/bin/python scripts/evaluate.py --seeds 5 --models gpt-oss:20b --spec-model gpt-oss:20b --think low --vision-model qwen3.5:9b
```

The Colab disk is wiped when the session ends, so download `runs/` and `results/` or copy them to Drive.

## 9. How to change things

| Goal | Where |
|---|---|
| Use another model | `--model`, or `Settings.model` in `config.py` |
| Change the attempt limit | `--max-attempts` |
| Loosen or tighten tolerances | constants at the top of `checks.py` |
| Change the load criteria | `F_MIN_HZ`, `SF_MIN`, `F_MARGIN` in `engineering.py` |
| Improve the model's code | `codegen_system.md` (contract, CadQuery cheat sheet, pitfalls), `example_plate.py` |
| Change how specs are read | `parse_spec.md` and the `PartSpec` field descriptions in `schemas.py` |
| Add a material | `MATERIALS` and `_KEYWORDS` in `engineering.py` |

**Adding a new kind of check:** add a field to `PartSpec` if the information isn't there yet, describe it in `parse_spec.md`, add the check in `derive_checks()` and a `_check_...` function in `checks.py`, then add a mutant test that the new check must catch. Keep it part-agnostic: a check should depend only on spec fields, never on what kind of part it is.

## 10. Status and limits

**Status:** 35 offline tests pass. The published evaluation (3 specs × 5 seeds, `gpt-oss:20b` with the `qwen3.5:9b` critic) passes 7 of 15 runs: [results/summary.md](results/summary.md), with every run in [runs/](runs/).

**Limits:**

- The checks trust the parsed spec. If the LLM misreads the shape or computes the wrong envelope, a wrong part can pass (e.g. an L bracket read as a flat plate), or a right one fail.
- The outline is not checked. A square plate has the same bounding box as a disc, so one published wheel spacer (seed 3) is square and still passed.
- The spec is parsed again after each question round, and the new parse can lose something the first one had. In the published sensor bracket runs it lost the 1 kg load, so the `engineering` check was not created.
- There is no volume check, because that would need a formula per part type. Extra or missing material inside the envelope can go unnoticed if it doesn't change the size, holes or thickness.
- Hole positions are not checked, only count, size, completeness and circular patterns. For example, all holes of an L bracket on one leg would pass.
- The `thickness` check assumes most of the surface belongs to walls of the nominal thickness. That's true for plates, sheets and discs, but not for chunky parts with varying wall thickness.
- The load check is a simple beam estimate, not a simulation.
- The code screening is not a real security sandbox.
