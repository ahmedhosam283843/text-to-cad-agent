"""Batch evaluation: specs x seeds (x models). Writes results/results.csv + results/summary.md.

    python scripts/evaluate.py --seeds 5
    python scripts/evaluate.py --seeds 3 --models qwen2.5-coder:7b qwen3.5:4b
    python scripts/evaluate.py --report-only          # re-aggregate existing results.csv
"""
from __future__ import annotations

import argparse
import csv
import json
import statistics as st
import sys
import traceback
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from cadagent.config import Settings  # noqa: E402
from cadagent.graph import run_spec  # noqa: E402

FIELDS = ["model", "spec", "seed", "status", "success", "pass_at_1", "attempts", "stop_reason", "final_score",
          "input_tokens", "output_tokens", "llm_calls", "llm_time_s", "wall_time_s",
          "failure_tags", "final_failed", "run_dir"]
# The local model has no API fee; for comparison, what the same tokens would cost on a hosted
# mid-size model (USD per 1M tokens, input/output).
HOSTED_PRICE = (3.0, 15.0)
MEANING = {   # plain-language failure modes, keyed by tag
    "geom:bbox": "wrong overall size or proportions",
    "geom:holes": "wrong number or diameter of holes",
    "geom:through": "holes blind, overlapping, or breaking out of an edge",
    "geom:pattern": "hole circle off-centre, wrong diameter or uneven spacing",
    "geom:wall": "material too thin somewhere (e.g. around holes)",
    "geom:thickness": "wrong wall/plate thickness",
    "geom:parametric": "not parametric (changing a parameter breaks or ignores it)",
    "geom:valid_solid": "not one closed solid (pieces not joined)",
    "geom:mass": "over the mass budget",
    "geom:engineering": "too flexible or weak for the load",
    "api": "calls a CadQuery function that does not exist, or with wrong arguments",
    "runtime": "Python error in the generated code",
    "syntax": "code does not parse", "contract": "PARAMS/build()/result contract missing",
    "forbidden": "forbidden import or call", "kernel": "CAD kernel (OpenCASCADE) operation failed",
    "crash": "CAD process crashed", "timeout": "code ran too long",
}


def _tag(check: str) -> str:
    return "geom:" + ("pattern" if check.startswith("pattern_") else check)


def failure_tags(summary: dict) -> str:
    """One tag per failed check (or error type) of every failed attempt."""
    tags = []
    for h in summary.get("attempt_history", []):
        if h["passed"]:
            continue
        tags += [h["error_type"]] if h["error_type"] != "geometry" else [_tag(c) for c in h["failed_checks"]]
    return ";".join(tags)


def final_failed(summary: dict) -> str:
    """What was still wrong with the exported (best) attempt of a run that did not succeed."""
    best = next((h for h in summary.get("attempt_history", []) if h["attempt"] == summary.get("final_attempt")), None)
    if summary.get("success") or best is None:
        return ""
    return ";".join([best["error_type"]] if best["error_type"] != "geometry" else [_tag(c) for c in best["failed_checks"]])


def run_all(specs, seeds, models, max_attempts, out_csv: Path, spec_model=None, vision_model=None, think=None):
    new = not out_csv.exists()
    with open(out_csv, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        for model in models:
            for spec in specs:
                for seed in seeds:
                    s = Settings(model=model, seed=seed, max_attempts=max_attempts, auto=True)
                    if spec_model is not None:
                        s.spec_model = spec_model
                    if vision_model is not None:
                        s.vision_model = vision_model
                    if think is not None:
                        s.think = think
                    label = f"{model} + {s.spec_model}" if s.spec_model and s.spec_model != model else model
                    label += f" + critic {s.vision_model}" if s.vision_model else ""
                    label += f" (think {s.think})" if s.think else ""
                    print(f"=== {label} | {spec.stem} | seed {seed}", flush=True)
                    try:
                        sm = run_spec(spec.read_text(encoding="utf-8"), spec.stem, s, tag=f"s{seed}")
                        row = {k: sm.get(k) for k in FIELDS if k in sm}
                        row.update(model=label, spec=spec.stem, seed=seed, failure_tags=failure_tags(sm),
                                   final_failed=final_failed(sm))
                    except Exception as e:  # noqa: BLE001
                        traceback.print_exc()
                        row = {"model": label, "spec": spec.stem, "seed": seed, "status": "crash",
                               "success": False, "failure_tags": f"agent_crash:{type(e).__name__}"}
                    print(f"    -> {row.get('status')} in {row.get('attempts')} attempts", flush=True)
                    w.writerow(row)
                    f.flush()


def report(out_csv: Path, out_md: Path):
    rows = list(csv.DictReader(open(out_csv, encoding="utf-8")))
    if not rows:
        print("no results yet")
        return
    num = lambda r, k: float(r[k]) if r.get(k) not in (None, "") else 0.0  # noqa: E731
    yes = lambda r, k: r.get(k) == "True"  # noqa: E731

    def stats(rs):
        n = len(rs)
        mean = lambda k, sub=rs: st.mean(num(r, k) for r in sub) if sub else float("nan")  # noqa: E731
        ok = [r for r in rs if yes(r, "success")]
        hosted = (mean("input_tokens") * HOSTED_PRICE[0] + mean("output_tokens") * HOSTED_PRICE[1]) / 1e6
        return (f"{n} | {sum(yes(r, 'success') for r in rs) / n:.0%} | {sum(yes(r, 'pass_at_1') for r in rs) / n:.0%} | "
                f"{mean('attempts'):.1f} | {mean('attempts', ok):.1f} | {mean('input_tokens'):.0f} / "
                f"{mean('output_tokens'):.0f} | {mean('llm_time_s'):.0f} | {mean('wall_time_s'):.0f} | {hosted:.3f}")

    models = sorted({r["model"] for r in rows})
    L = ["# Evaluation results", "",
         f"Model(s): {', '.join(models)}. Every spec is run once per seed in `--auto` mode (default answers to the",
         "clarifying questions). Success = all hard checks pass within the attempt limit.", "",
         "## Success rate, attempts and cost per spec", "",
         "| model | spec | runs | success rate | first-try success | mean attempts | attempts when successful "
         "| tokens in / out | LLM time s | wall time s | hosted-equiv $ |",
         "|---|---|---|---|---|---|---|---|---|---|---|"]
    by = defaultdict(list)
    for r in rows:
        by[(r["model"], r["spec"])].append(r)
    for (m, s_), rs in sorted(by.items()):
        L.append(f"| {m} | {s_} | {stats(rs)} |")
    for m in models:
        L.append(f"| {m} | **all specs** | {stats([r for r in rows if r['model'] == m])} |")
    L += ["", "Cost: the local model has no API fee, so the cost of a spec is its run time and tokens. "
          f"`hosted-equiv $` is what the same tokens would cost on a hosted model at ${HOSTED_PRICE[0]:g} / "
          f"${HOSTED_PRICE[1]:g} per million input / output tokens. `attempts when successful` is nan if no run succeeded.",
          "", "## Typical failure modes", "",
          "What was still wrong in the exported model of runs that did not succeed (share of those runs):", "",
          "| spec | failed runs | still failing at the end |", "|---|---|---|"]
    for (m, s_), rs in sorted(by.items()):
        failed = [r for r in rs if not yes(r, "success")]
        c = Counter(t for r in failed for t in set((r.get("final_failed") or "").split(";")) if t)
        top = ", ".join(f"{t} ({k / len(failed):.0%})" for t, k in c.most_common(4)) if failed else "-"
        L.append(f"| {s_} | {len(failed)} / {len(rs)} | {top} |")
    tags = Counter(t for r in rows for t in (r.get("failure_tags") or "").split(";") if t)
    total = sum(tags.values())
    L += ["", "All failed attempts, by failure mode:", "", "| failure mode | meaning | attempts | share |",
          "|---|---|---|---|"]
    L += [f"| {t} | {MEANING.get(t, '')} | {c} | {c / total:.0%} |" for t, c in tags.most_common()]
    out_md.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--specs", nargs="*", default=sorted(str(p) for p in (ROOT / "specs").glob("*.txt")))
    ap.add_argument("--seeds", type=int, default=5)
    ap.add_argument("--models", nargs="*", default=[Settings().model])
    ap.add_argument("--max-attempts", type=int, default=5)
    ap.add_argument("--spec-model", default=None, help='model that reads the spec (default qwen3:8b; "" = same)')
    ap.add_argument("--think", default=None, help='reasoning of the code and spec models: "true"/"false", '
                    'or "low"/"medium"/"high" for gpt-oss (default: model default, spec model off)')
    ap.add_argument("--vision-model", default=None, help="vision model for the critique node (default off)")
    ap.add_argument("--report-only", action="store_true")
    args = ap.parse_args()
    out_dir = ROOT / "results"
    out_dir.mkdir(exist_ok=True)
    csv_path = out_dir / "results.csv"
    if not args.report_only:
        from cadagent.llm import LLMClient
        for m in args.models:
            s = Settings(model=m)
            if args.spec_model is not None:
                s.spec_model = args.spec_model
            if args.vision_model is not None:
                s.vision_model = args.vision_model
            LLMClient(s).preflight()
            LLMClient(s, role="spec").preflight()
            if s.vision_model:
                LLMClient(s, role="vision").preflight()
        run_all([Path(s) for s in args.specs], list(range(args.seeds)), args.models, args.max_attempts, csv_path,
                args.spec_model, args.vision_model, args.think)
    report(csv_path, out_dir / "summary.md")


if __name__ == "__main__":
    main()
