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

FIELDS = ["model", "spec", "seed", "status", "success", "pass_at_1", "attempts", "final_score",
          "input_tokens", "output_tokens", "llm_calls", "llm_time_s", "wall_time_s",
          "failure_tags", "run_dir"]
# Hosted reference price for "what would the same tokens cost" (USD per 1M tokens, in/out).
HOSTED_PRICE = (3.0, 15.0)


def failure_tags(summary: dict) -> str:
    tags = []
    for h in summary.get("attempt_history", []):
        if h["passed"]:
            continue
        tags += [h["error_type"]] if h["error_type"] != "geometry" else [f"geom:{c}" for c in h["failed_checks"]]
    return ";".join(tags)


def run_all(specs, seeds, models, max_attempts, out_csv: Path):
    new = not out_csv.exists()
    with open(out_csv, "a", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        for model in models:
            for spec in specs:
                for seed in seeds:
                    s = Settings(model=model, seed=seed, max_attempts=max_attempts, auto=True)
                    print(f"=== {model} | {spec.stem} | seed {seed}", flush=True)
                    try:
                        sm = run_spec(spec.read_text(encoding="utf-8"), spec.stem, s, tag=f"s{seed}")
                        row = {k: sm.get(k) for k in FIELDS if k in sm}
                        row.update(model=model, spec=spec.stem, seed=seed, failure_tags=failure_tags(sm))
                    except Exception as e:  # noqa: BLE001
                        traceback.print_exc()
                        row = {"model": model, "spec": spec.stem, "seed": seed, "status": "crash",
                               "success": False, "failure_tags": f"agent_crash:{type(e).__name__}"}
                    print(f"    -> {row.get('status')} in {row.get('attempts')} attempts", flush=True)
                    w.writerow(row)
                    f.flush()


def report(out_csv: Path, out_md: Path):
    rows = list(csv.DictReader(open(out_csv, encoding="utf-8")))
    groups = defaultdict(list)
    for r in rows:
        groups[(r["model"], r["spec"])].append(r)
    num = lambda r, k: float(r[k]) if r.get(k) not in (None, "") else 0.0  # noqa: E731
    lines = ["# Evaluation results", "",
             "| model | spec | runs | pass@1 | pass@N | mean attempts | in tok | out tok | LLM s | wall s | hosted-equiv $ |",
             "|---|---|---|---|---|---|---|---|---|---|---|"]
    for (m, s), rs in sorted(groups.items()):
        n = len(rs)
        p1 = sum(r["pass_at_1"] == "True" for r in rs) / n
        pn = sum(r["success"] == "True" for r in rs) / n
        mean = lambda k: st.mean(num(r, k) for r in rs)  # noqa: E731
        hosted = (mean("input_tokens") * HOSTED_PRICE[0] + mean("output_tokens") * HOSTED_PRICE[1]) / 1e6
        lines.append(f"| {m} | {s} | {n} | {p1:.0%} | {pn:.0%} | {mean('attempts'):.1f} | {mean('input_tokens'):.0f} | "
                     f"{mean('output_tokens'):.0f} | {mean('llm_time_s'):.0f} | {mean('wall_time_s'):.0f} | {hosted:.3f} |")
    tags = Counter(t for r in rows for t in (r.get("failure_tags") or "").split(";") if t)
    lines += ["", "## Failure taxonomy (all failed attempts)", "", "| tag | count |", "|---|---|"]
    lines += [f"| {t} | {c} |" for t, c in tags.most_common()]
    out_md.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--specs", nargs="*", default=sorted(str(p) for p in (ROOT / "specs").glob("*.txt")))
    ap.add_argument("--seeds", type=int, default=5)
    ap.add_argument("--models", nargs="*", default=[Settings().model])
    ap.add_argument("--max-attempts", type=int, default=5)
    ap.add_argument("--report-only", action="store_true")
    args = ap.parse_args()
    out_dir = ROOT / "results"
    out_dir.mkdir(exist_ok=True)
    csv_path = out_dir / "results.csv"
    if not args.report_only:
        from cadagent.llm import LLMClient
        for m in args.models:
            LLMClient(Settings(model=m)).preflight()
        run_all([Path(s) for s in args.specs], list(range(args.seeds)), args.models, args.max_attempts, csv_path)
    report(csv_path, out_dir / "summary.md")


if __name__ == "__main__":
    main()
