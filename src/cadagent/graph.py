"""LangGraph wiring:

parse_spec --(complete)--> derive_checks -> generate -> execute -> verify --(pass or cap)--> export
    |   ^                                                    ^              |
    |   +-- ask_human <-- plan_assumptions                   +-- repair <---+ (fail & attempts left)
    +--(incomplete)-----------^                                     ^-- critique <-+ (with a vision model)
- ask_human appends the Q&A to the spec text and parse_spec runs once more.
- repair goes to export early if it only gets back code that was already tried.
- critique (optional): a vision model looks at the failed attempt's render and adds hints for repair.
"""
from __future__ import annotations

import json
import re
import time
from datetime import datetime
from functools import partial
from pathlib import Path
from typing import Callable, Optional

from langgraph.checkpoint.memory import MemorySaver
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command

from .config import Settings
from .llm import LLMClient
from .nodes.common import Ctx
from .nodes.loop import (critique, derive_checks, execute, export, generate, repair, route_after_repair,
                         route_after_verify, verify)
from .nodes.parse import ask_human, parse_spec, plan_assumptions, route_after_parse
from . import schemas
from .schemas import AgentState

# the checkpointer may restore our own pydantic models (PartSpec, LLMUsage, ...) when the graph resumes
_SERDE = JsonPlusSerializer(allowed_msgpack_modules=[(schemas.__name__, n) for n, c in vars(schemas).items()
                                                     if isinstance(c, type) and issubclass(c, schemas.BaseModel)])


def build_graph(ctx: Ctx):
    g = StateGraph(AgentState)
    for name, fn in [("parse_spec", parse_spec), ("plan_assumptions", plan_assumptions), ("ask_human", ask_human),
                     ("derive_checks", derive_checks), ("generate", generate), ("execute", execute),
                     ("verify", verify), ("critique", critique), ("repair", repair), ("export", export)]:
        g.add_node(name, partial(fn, ctx=ctx))
    g.add_edge(START, "parse_spec")
    g.add_conditional_edges("parse_spec", route_after_parse, ["plan_assumptions", "derive_checks"])
    g.add_edge("plan_assumptions", "ask_human")
    g.add_edge("ask_human", "parse_spec")      # re-parse spec + clarification answers
    g.add_edge("derive_checks", "generate")
    g.add_edge("generate", "execute")
    g.add_edge("execute", "verify")
    g.add_conditional_edges("verify", route_after_verify, ["critique", "repair", "export"])
    g.add_edge("critique", "repair")
    g.add_conditional_edges("repair", route_after_repair, ["execute", "export"])
    g.add_edge("export", END)
    return g.compile(checkpointer=MemorySaver(serde=_SERDE))


def _slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")[:40] or "spec"


def run_spec(spec_text: str, name: str, settings: Settings, llm: Optional[LLMClient] = None,
             answer_fn: Optional[Callable[[dict], str]] = None, tag: str = "") -> dict:
    """Run the agent on one spec; returns summary.json contents."""
    ctx = Ctx(settings=settings, llm=llm or LLMClient(settings),
              spec_llm=llm or LLMClient(settings, role="spec"),   # a test's scripted LLM plays every role
              vision_llm=(llm or LLMClient(settings, role="vision")) if settings.vision_model else None)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_dir = Path(settings.runs_dir) / f"{stamp}_{_slug(name)}{('_' + tag) if tag else ''}"
    run_dir.mkdir(parents=True, exist_ok=True)

    graph = build_graph(ctx)
    cfg = {"configurable": {"thread_id": run_dir.name}, "recursion_limit": 100}
    init = {"spec_text": spec_text, "spec_name": name, "run_dir": str(run_dir), "auto": settings.auto,
            "max_rounds": settings.max_clarify_rounds, "rounds": 0,
            "max_attempts": settings.max_attempts, "t_start": time.time(), "attempt": 0,
            "critic": ctx.vision_llm is not None}
    out = graph.invoke(init, cfg)
    for _ in range(5):              # human in the loop (interactive mode only)
        if "__interrupt__" not in out:
            break
        payload = out["__interrupt__"][0].value
        answer = answer_fn(payload) if answer_fn else ""
        # resume value must be truthy, so wrap it (an empty value would mean "no resume")
        out = graph.invoke(Command(resume={"answer": answer or ""}), cfg)
    else:
        raise RuntimeError("graph kept interrupting")

    summary_path = run_dir / "summary.json"
    summary = json.loads(summary_path.read_text(encoding="utf-8"))
    summary["run_dir"] = str(run_dir)
    summary_path.write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
    return summary
