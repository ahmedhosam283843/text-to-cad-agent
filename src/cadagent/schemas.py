"""Typed data passed between graph nodes."""
from __future__ import annotations

import operator
from typing import Annotated, Literal, Optional, TypedDict

from pydantic import BaseModel, Field


# ---------------------------------------------------------------- LLM outputs
class Param(BaseModel):
    name: str = Field(description="snake_case parameter name")
    value: float
    unit: str = "mm"
    source: Literal["spec", "assumed"] = "spec"
    note: str = ""


class HoleGroup(BaseModel):
    count: int
    diameter: float
    location: str = Field("", description="where the holes are, in the words of the spec")
    pattern: Literal["single", "linear", "circular", "grid", "unspecified"] = "unspecified"
    pcd: Optional[float] = Field(None, description="for a circular pattern: diameter of the circle through the hole centres, mm")
    through: bool = True


class LoadCase(BaseModel):
    mass_kg: float = Field(description="mass of the item the part carries, kg")
    g_load: float = Field(10.0, description="design acceleration in g")
    arm_mm: Optional[float] = Field(None, description="lever arm: distance from the fixed mounting to the carried item, mm")
    section_width_mm: Optional[float] = Field(None, description="width of the wall/plate that carries the load, mm")


class PartSpec(BaseModel):
    """Structured, part-agnostic reading of the written spec (output of parse_spec)."""
    name: str = Field(description="short name of the part")
    description: str = Field("", description="how the part is shaped, in plain geometric terms")
    params: list[Param] = Field(default_factory=list, description="every dimension as a named value")
    thickness_param: Optional[str] = Field(None, description="name of the param that is the nominal wall/plate thickness")
    envelopes: list[list[float]] = Field(default_factory=list,
                                         description="overall bounding-box size [a, b, c] in mm that the spec implies; "
                                                     "list several only if the spec is ambiguous")
    holes: list[HoleGroup] = Field(default_factory=list)
    material: Optional[str] = None
    mass_budget_g: Optional[float] = None
    load: Optional[LoadCase] = None
    missing_info: list[str] = Field(default_factory=list, description="information needed but not given")
    assumptions: list[str] = Field(default_factory=list)
    completeness: float = Field(1.0, ge=0, le=1, description="0..1, how fully the spec defines the geometry")

    def p(self, name: str | None, default: float | None = None) -> float | None:
        for prm in self.params:
            if prm.name == name:
                return prm.value
        return default

    def set_p(self, name: str, value: float, source: str = "assumed", note: str = "") -> None:
        for prm in self.params:
            if prm.name == name:
                prm.value, prm.source, prm.note = value, source, note or prm.note
                return
        self.params.append(Param(name=name, value=value, source=source, note=note))

    def params_dict(self) -> dict[str, float]:
        return {p.name: p.value for p in self.params}

    @property
    def thickness(self) -> float | None:
        return self.p(self.thickness_param)


class Question(BaseModel):
    question: str
    default_answer: str = Field(description="concrete answer to use if nobody answers, with numbers and units")
    rationale: str = ""


class AssumptionPlan(BaseModel):
    """Output of plan_assumptions: one proposed default per open item."""
    questions: list[Question] = Field(default_factory=list, max_length=10)


# ---------------------------------------------------------------- checks
class Check(BaseModel):
    id: str
    kind: str                      # valid | bbox | volume | holes | hole_groups | through | pattern | wall | param | mass | ...
    description: str
    hard: bool = True
    expected: dict = Field(default_factory=dict)


class CheckResult(BaseModel):
    id: str
    passed: bool
    hard: bool
    measured: str = ""
    expected: str = ""
    hint: str = ""


class CheckReport(BaseModel):
    results: list[CheckResult] = Field(default_factory=list)

    @property
    def passed(self) -> bool:
        return all(r.passed for r in self.results if r.hard)

    @property
    def score(self) -> float:
        hard = [r for r in self.results if r.hard]
        return sum(r.passed for r in hard) / len(hard) if hard else 0.0

    def failed(self, hard_only: bool = True) -> list[CheckResult]:
        return [r for r in self.results if not r.passed and (r.hard or not hard_only)]

    def table(self) -> str:
        lines = ["| check | hard | pass | measured | expected |", "|---|---|---|---|---|"]
        for r in self.results:
            lines.append(f"| {r.id} | {'Y' if r.hard else 'n'} | {'PASS' if r.passed else 'FAIL'} | {r.measured} | {r.expected} |")
        return "\n".join(lines)


# ---------------------------------------------------------------- execution
class ExecResult(BaseModel):
    ok: bool
    error_type: Optional[str] = None   # syntax | forbidden | api | kernel | no_result | runtime | timeout | crash
    error: str = ""
    traceback_tail: str = ""
    hints: list[str] = Field(default_factory=list)
    metrics: dict = Field(default_factory=dict)
    duration_s: float = 0.0
    step_path: Optional[str] = None
    stl_path: Optional[str] = None


class Critique(BaseModel):
    """What a vision model sees in the iso view of a failed attempt, described without the spec (so it cannot just
    repeat it). Repair, which has the spec, does the comparing. Advice only, never a check."""
    pieces: str = Field(description="each plate, disc or block: flat or upright, and where it touches the others")
    holes: str = Field(description="which piece each hole is on, and whether any hole runs into another or an edge")


class LLMUsage(BaseModel):
    node: str
    model: str
    input_tokens: int = 0
    output_tokens: int = 0
    duration_s: float = 0.0


class AttemptRecord(BaseModel):
    attempt: int
    code_hash: str
    passed: bool
    score: float
    error_type: Optional[str] = None
    failed_checks: list[str] = Field(default_factory=list)
    dir: str = ""


# ---------------------------------------------------------------- LangGraph state
class AgentState(TypedDict, total=False):
    # inputs
    spec_text: str
    spec_name: str
    run_dir: str
    auto: bool
    max_attempts: int
    t_start: float
    # derived
    spec: Optional[PartSpec]
    plan: Optional[AssumptionPlan]
    clarifications: str             # all Q&A rounds so far, appended to the spec text when re-parsing
    clarified: bool
    rounds: int                     # clarification rounds done
    max_rounds: int
    checks: list[Check]
    # loop
    code: str
    exec_result: Optional[ExecResult]
    report: Optional[CheckReport]
    attempt: int
    history: Annotated[list[AttemptRecord], operator.add]
    usage: Annotated[list[LLMUsage], operator.add]
    best: Optional[AttemptRecord]
    best_report: Optional[CheckReport]
    stalled: bool                   # repair produced only code that was already tried -> stop early
    critic: bool                    # a vision model is set: failed attempts go through critique before repair
    critiques: Annotated[list[dict], operator.add]     # {"attempt": n, "pieces": str, "holes": str} per critiqued attempt
    status: str
