# CADAgent guide: how everything works, file by file

This guide explains the whole project. For setup and commands only, see [README.md](README.md).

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
```

Each box is a **node**. Nodes share one **state**: the spec, the code, the latest report, the attempt number and the history.

| # | Node | Uses LLM | Does |
|---|---|---|---|
| 1 | `parse_spec` | yes | text → generic structured spec (`PartSpec`) |
| 2 | `plan_assumptions` | yes | asks up to 5 questions, each with a default answer |
| 3 | `ask_human` | no | collects answers, then sends the spec back to step 1 |
| 4 | `derive_checks` | no | builds the acceptance tests |
| 5 | `generate` | yes | writes CadQuery code |
| 6 | `execute` | no | runs the code safely and measures the part |
| 7 | `verify` | no | grades the measurements |
| 8 | `repair` | yes | rewrites the code using the feedback |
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
- On the second pass (after the questions), a part that carries a load goes through the **engineering tool**. If the wall is too thin for the load, it is raised to the thinnest standard thickness that passes, and this is recorded as an assumption.

### 2. plan_assumptions

- The model sees the spec, what's missing, and, if a load is known, a table from the engineering tool showing the thickness needed for several lever arms and widths.
- It returns up to 5 questions, each with a concrete default answer and a reason. Together, the defaults must define the whole part.
- The questions are written to `assumptions.md`.

### 3. ask_human

- Interactive: the workflow pauses, and you answer each question in your own words or press Enter to accept the default.
- `--auto`: the default answers are used.
- The answers are added to the spec text as a "Clarifications" section, and the spec goes back to `parse_spec`. That second parse always continues to `derive_checks`, so there's at most one round of questions.
- This node contains no LLM call, because LangGraph re-runs a paused node from its start when it resumes.

### 4. derive_checks

Turns the spec into tests (see [section 5](#5-the-checks)). Each test is added only if the spec has the information it needs.

### 5. generate

The model receives the code rules, a CadQuery cheat sheet, one worked example (a T-shaped stand, not a test part), the spec and the tests. Its code must follow this contract:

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

Failures are labelled by type: `syntax`, `forbidden`, `contract`, `api`, `kernel`, `no_result`, `runtime`, `timeout` or `crash`.

### 7. verify

Runs every test and records pass or fail with measured and expected values. The **score** is the share of hard tests passed; code that did not run scores 0. The best-scoring attempt is remembered. A PNG preview is saved.

### 8. repair

The model receives the spec, its previous code, what went wrong (results table or error and traceback), targeted hints, and one line about each earlier attempt. If it returns code identical to an earlier attempt (comments ignored), the temperature (randomness) is raised and it is asked once more.

### 9. export

| Status | Meaning |
|---|---|
| `success` | all hard tests passed |
| `partial` | attempts used up; the best attempt is exported |
| `failed` | no attempt produced anything that scored above 0 |

The STEP and STL files are moved into `final/`, and the models of other attempts are deleted to save space.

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
| `holes` | holes | cylindrical faces whose normals point inward | right count per diameter (±0.1 mm), no extra holes |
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
└── runs/ results/ slides/ outputs and presentation
```

### Project root

| File | Purpose |
|---|---|
| [README.md](README.md) | Setup, commands, output layout, verification table |
| `GUIDE.md` | This document |
| [pyproject.toml](pyproject.toml) | Package name, Python version, dependencies, test settings |
| [.gitignore](.gitignore) | Keeps the virtual environment and caches out of Git |

### Core: `src/cadagent/`

**[graph.py](src/cadagent/graph.py)** connects the nodes.
- `build_graph()` defines the nodes, the order, the two decision points, and the loop from `ask_human` back to `parse_spec`.
- `run_spec()` is the main entry point: it creates the run folder, runs the graph, handles pauses for questions, and returns the summary.

**[config.py](src/cadagent/config.py)** holds all settings in `Settings`.

| Setting | Default |
|---|---|
| model | `qwen2.5-coder:7b` |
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
- It also supports a hosted Anthropic model as a comparison baseline (needs the `hosted` extra).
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

**[parse.py](src/cadagent/nodes/parse.py)** contains `parse_spec`, the clean-up function `normalize_spec`, the load sizing `apply_load_sizing`, and the rule that decides whether to ask questions.

**[assume.py](src/cadagent/nodes/assume.py)** contains `plan_assumptions` and `ask_human`.

**[loop.py](src/cadagent/nodes/loop.py)** contains the rest: `derive_checks`, `generate`, `ast_screen`, `execute`, `verify`, `repair` and `export`.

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

**[render.py](src/cadagent/geometry/render.py)** draws an angled view and a top view to a PNG.

### Prompts: `src/cadagent/prompts/`

None of these mention a specific part type.

| File | Used by | Content |
|---|---|---|
| [parse_spec.md](src/cadagent/prompts/parse_spec.md) | parse_spec | how to fill the generic spec without inventing values |
| [plan_assumptions.md](src/cadagent/prompts/plan_assumptions.md) | plan_assumptions | how to ask questions and choose standard engineering defaults |
| [codegen_system.md](src/cadagent/prompts/codegen_system.md) | generate, repair | the code contract |
| [cheatsheet.md](src/cadagent/prompts/cheatsheet.md) | generate, repair | allowed CadQuery calls and common mistakes |
| [example_plate.py](src/cadagent/prompts/example_plate.py) | generate, repair | a worked example (T-shaped stand) |
| [repair.md](src/cadagent/prompts/repair.md) | repair | template for the failure feedback |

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
| [test_graph_offline.py](tests/test_graph_offline.py) | the whole workflow with the fake model: repair, questions and re-parse, auto defaults, load sizing, attempt limit |

The three reference models exist only in the tests; the agent never sees them.

## 7. What a run saves

```
runs/<date>_<time>_<spec>/
├── spec.txt                     the input
├── config.json                  settings used
├── parsed_spec.json             first parse: input, raw model output, cleaned spec
├── parsed_spec_clarified.json   second parse, only if questions were asked
├── final_spec.json              the spec used for the checks
├── assumptions.md               questions, answers, engineering table, final parameters
├── checks.json                  the acceptance tests
├── attempt_01/
│   ├── prompt.txt               what the model was asked
│   ├── llm_response.txt         what it answered
│   ├── code.py                  extracted code
│   ├── result.json              execution outcome and measurements
│   ├── report.json              pass/fail per test
│   └── render.png               picture (only if the code ran)
├── final/                       model.step, model.stl, render.png, code.py, report.md
├── events.jsonl                 one line per step
└── summary.json                 status, attempts, tokens, time
```

`stdout.txt` and `stderr.txt` appear only if the code printed something.

**To investigate a failure:** open `summary.json`, then the failing attempt's `report.json` and `render.png`, then `code.py`. If the report looks wrong, compare `parsed_spec.json` with the spec text: the checks are only as good as the parse.

## 8. How to run it

Run these from the project folder in PowerShell.

```powershell
.venv\Scripts\python -m pip install -e .[dev]

# install Ollama from https://ollama.com/download, then:
ollama pull qwen2.5-coder:7b

.venv\Scripts\python scripts\run_agent.py specs\bracket.txt
.venv\Scripts\python scripts\run_agent.py specs\sensor_bracket.txt          # asks questions
.venv\Scripts\python scripts\run_agent.py specs\sensor_bracket.txt --auto   # uses defaults
.venv\Scripts\python scripts\run_agent.py --text "Flange 100 mm OD, 10 mm thick, 4 x 8 mm holes on 80 mm PCD"
.venv\Scripts\python scripts\evaluate.py --seeds 5
.venv\Scripts\python -m pytest -q                                           # no LLM needed
```

## 9. How to change things

| Goal | Where |
|---|---|
| Use another model | `--model`, or `Settings.model` in `config.py` |
| Change the attempt limit | `--max-attempts` |
| Loosen or tighten tolerances | constants at the top of `checks.py` |
| Change the load criteria | `F_MIN_HZ`, `SF_MIN`, `F_MARGIN` in `engineering.py` |
| Improve the model's code | `cheatsheet.md`, `codegen_system.md`, `example_plate.py` |
| Change how specs are read | `parse_spec.md` and the `PartSpec` field descriptions in `schemas.py` |
| Add a material | `MATERIALS` and `_KEYWORDS` in `engineering.py` |

**Adding a new kind of check:** add a field to `PartSpec` if the information isn't there yet, describe it in `parse_spec.md`, add the check in `derive_checks()` and a `_check_...` function in `checks.py`, then add a mutant test that the new check must catch. Keep it part-agnostic: a check should depend only on spec fields, never on what kind of part it is.

## 10. Status and limits

**Status:** the code and its 22 offline tests are in place. The agent hasn't been run with a real language model yet, so there are no success rates, evaluation results or slides.

**Limits:**

- The checks trust the parsed spec. If the LLM misreads a number or computes the wrong envelope, a wrong part can pass, or a right one fail.
- There is no volume check, because that would need a formula per part type. Extra or missing material inside the envelope can go unnoticed if it doesn't change the size, holes or thickness.
- Hole positions are not checked, only count, size, completeness and circular patterns. For example, all holes of an L bracket on one leg would pass.
- The `thickness` check assumes most of the surface belongs to walls of the nominal thickness. That's true for plates, sheets and discs, but not for chunky parts with varying wall thickness.
- The load check is a simple beam estimate, not a simulation.
- The code screening is not a real security sandbox.
- In `result.json`, the stored STEP and STL paths point to the attempt folder, although those files are later moved to `final/` or deleted.
