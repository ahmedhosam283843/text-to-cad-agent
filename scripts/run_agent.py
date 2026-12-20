"""Run the text-to-CAD agent on one spec.

    python scripts/run_agent.py specs/bracket.txt
    python scripts/run_agent.py specs/sensor_bracket.txt            # interactive: answers clarifying questions
    python scripts/run_agent.py specs/sensor_bracket.txt --auto     # take engineering defaults
    python scripts/run_agent.py --text "Flange 100 mm OD, 10 mm thick, 4 holes 8 mm on 80 mm PCD"
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cadagent.config import Settings  # noqa: E402
from cadagent.graph import run_spec  # noqa: E402


def ask_cli(payload: dict) -> str:
    print(f"\nThe spec is incomplete (round {payload['round']}). Missing values and proposed defaults:\n")
    for i, q in enumerate(payload["items"], 1):
        print(f"  {i}. {q['question']}: {q['default_answer']}" + (f"   ({q['rationale']})" if q.get("rationale") else ""))
    print("\nAnswer any of them in one line, e.g. \"1: 120 mm, 3: steel\" or in your own words.")
    return input("Press Enter to accept all defaults > ").strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec", nargs="?", help="path to a .txt spec")
    ap.add_argument("--text", help="spec text instead of a file")
    ap.add_argument("--model", default=None)
    ap.add_argument("--spec-model", default=None, help='model that reads the spec (default qwen3:8b; "" = --model)')
    ap.add_argument("--think", default=None, help='reasoning of the code and spec models: "true"/"false", '
                    'or "low"/"medium"/"high" for gpt-oss (default: model default, spec model off)')
    ap.add_argument("--vision-model", default=None,
                    help="vision model that describes failed attempts for repair, e.g. gemma4:e2b (default off)")
    ap.add_argument("--max-attempts", type=int, default=5)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--auto", action="store_true", help="do not ask, accept default assumptions")
    args = ap.parse_args()

    if not args.spec and not args.text:
        ap.error("give a spec file or --text")
    text = args.text or Path(args.spec).read_text(encoding="utf-8")
    name = Path(args.spec).stem if args.spec else "custom"
    s = Settings(max_attempts=args.max_attempts, seed=args.seed, auto=args.auto)
    if args.model:
        s.model = args.model
    if args.spec_model is not None:
        s.spec_model = args.spec_model
    if args.vision_model is not None:
        s.vision_model = args.vision_model
    if args.think is not None:
        s.think = args.think
    from cadagent.llm import LLMClient
    LLMClient(s).preflight()
    LLMClient(s, role="spec").preflight()
    if s.vision_model:
        LLMClient(s, role="vision").preflight()
    summary = run_spec(text, name, s, answer_fn=None if args.auto else ask_cli)
    print(json.dumps({k: summary[k] for k in ("status", "attempts", "input_tokens", "output_tokens",
                                               "wall_time_s", "run_dir")}, indent=2))


if __name__ == "__main__":
    main()
