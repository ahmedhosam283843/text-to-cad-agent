<div align="center">

# CADAgent

**A text-to-CAD agent that measures its own parts and fixes what is wrong.**

![Python](https://img.shields.io/badge/Python-3.10--3.12-3776ab?logo=python&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-agent%20loop-1c3c3c)
![CadQuery](https://img.shields.io/badge/CadQuery-STEP%20%2B%20STL-2f6fa8)
![Ollama](https://img.shields.io/badge/Ollama-100%25%20local%20models-000000?logo=ollama&logoColor=white)

<img src="docs/demo.gif" width="880" alt="A written wheel spacer spec becomes a 3D part. In attempt 1 the five bolt holes break out of the edge, one check fails, the model changes one line, and attempt 2 passes all seven checks.">

<sub>A real run: <a href="runs/20261223_171737_wheel_spacer_s0/report.md">wheel spacer, seed 0</a>, finished in 149 s on a Colab T4.</sub>

</div>

Write what you need in plain words. A local LLM turns it into a parametric CadQuery script, plain Python builds and
measures the solid, and every failed measurement goes back to the model, for up to five attempts.

- **The model proposes, Python judges.** Validity, size, holes and wall thickness are measured on the real solid, loads
  are checked with beam formulas. The LLM never grades its own work.
- **No built-in part knowledge.** Every spec becomes the same generic structure, and all checks are derived from it.
- **It asks before it builds.** A dimension the spec reader finds missing, or cannot trace to your text, becomes a
  question with a suggested default.

## How it works

<img src="docs/pipeline.svg" width="880" alt="Pipeline: spec.txt, parse_spec, ask_human if a value is missing, derive_checks, generate, execute, verify. On fail: critique, repair, execute again. On pass: export to STEP, STL, script and report.">

## Results

Three specs, five seeds each, at most five attempts. These are the final parts of all 15 runs:

<img src="docs/results.gif" width="880" alt="The 15 final parts rotating: wheel spacer 5 of 5 passed, sensor bracket 2 of 5, L bracket 0 of 5.">

| Spec | Passed | First try | Mean attempts | Mean time |
|---|---|---|---|---|
| Wheel spacer | 5 / 5 | 3 / 5 | 1.6 | 113 s |
| Sensor bracket | 2 / 5 | 0 / 5 | 3.0 | 343 s |
| L bracket | 0 / 5 | 0 / 5 | 5.0 | 660 s |
| **All** | **7 / 15 (47%)** | **3 / 15** | **3.2** | **372 s** |

What the pictures show that the numbers do not:

- **One wheel spacer is square** (yellow). It has the right size and holes, and no check compares the outline yet.
- **Both passing sensor brackets are plain flat plates** (yellow). The spec reader lost the 1 kg load after the questions, so the
  strength check never ran.
- **The L bracket is never a bent plate.** The model makes a flat L or a solid L-shaped block; the size, thickness and
  hole checks reject them.

<sub>`gpt-oss:20b` reads the spec and writes the code, `qwen3.5:9b` describes failed parts, on a Colab T4.
[Full tables](results/summary.md) · [every run](runs/) · earlier run with 7B and 8B models on a 6 GB laptop GPU:
[5 / 15](https://github.com/ahmedhosam283843/text-to-cad-agent/blob/7c19fc6/results/summary.md)</sub>

## Quick start

Needs Python 3.10 to 3.12 and [Ollama](https://ollama.com/download). The default models fit a 6 GB GPU.

```powershell
git clone https://github.com/ahmedhosam283843/text-to-cad-agent.git
cd text-to-cad-agent
python -m venv .venv
.venv\Scripts\python -m pip install -e .
ollama pull qwen2.5-coder:7b
ollama pull qwen3:8b

.venv\Scripts\python scripts\run_agent.py --text "Flange 100 mm OD, 10 mm thick, 4 x 8 mm holes on 80 mm PCD"
```

The agent asks its questions in the terminal, then saves the STEP, STL, script, pictures and report in `runs/`.

**More in [GUIDE.md](GUIDE.md):** [options, bigger models and Colab](GUIDE.md#8-how-to-run-it) ·
[every check](GUIDE.md#5-the-checks) · [how each step works](GUIDE.md#3-how-the-agent-works) ·
[limits](GUIDE.md#10-status-and-limits)
