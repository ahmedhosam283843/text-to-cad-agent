"""Draws docs/pipeline.png, the pipeline diagram shown in the README.  python docs/make_pipeline_diagram.py"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402

LLM, DET, IO = ("#dbeafe", "#2563eb"), ("#f1f5f9", "#64748b"), ("#dcfce7", "#16a34a")
VIS = ("#f3e8ff", "#9333ea")                                 # optional vision model
W, H = 2.5, 1.05                                            # box size

fig, ax = plt.subplots(figsize=(16, 8.4), dpi=150)
ax.set_xlim(0, 17.6)
ax.set_ylim(-2.6, 9.4)
ax.axis("off")


def lane(y0, y1, title):
    ax.add_patch(FancyBboxPatch((0.2, y0), 17.2, y1 - y0, boxstyle="round,pad=0,rounding_size=0.25",
                                fc="#fafafa", ec="#d4d4d8", lw=1.2, zorder=0))
    ax.text(0.45, y1 - 0.32, title, fontsize=12.5, weight="bold", color="#3f3f46", va="top")


def box(x, y, title, sub, colors, w=W, ls="-"):
    fc, ec = colors
    ax.add_patch(FancyBboxPatch((x - w / 2, y - H / 2), w, H, boxstyle="round,pad=0.02,rounding_size=0.18",
                                fc=fc, ec=ec, lw=1.8, ls=ls, zorder=2))
    ax.text(x, y + 0.2, title, ha="center", va="center", fontsize=12, weight="bold", family="monospace",
            color="#0f172a", zorder=3)
    ax.text(x, y - 0.22, sub, ha="center", va="center", fontsize=9.2, color="#334155", zorder=3, linespacing=1.15)


def arrow(a, b, label="", rad=0.0, lx=0.0, ly=0.0, dashed=False, color="#475569"):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=16, lw=1.6, color=color, zorder=1,
                                 connectionstyle=f"arc3,rad={rad}", linestyle="--" if dashed else "-",
                                 shrinkA=2, shrinkB=2))
    if label:
        ax.text((a[0] + b[0]) / 2 + lx, (a[1] + b[1]) / 2 + ly, label, ha="center", va="center", fontsize=9.5,
                color="#1f2937", style="italic", bbox=dict(fc="white", ec="none", pad=1.2), zorder=4)


# lanes
lane(5.0, 9.1, "1 · Understand the spec")
lane(-1.7, 4.6, "2 · Build and verify")

# lane 1
y1 = 6.6
box(1.75, y1, "spec text", "written requirements", IO, w=2.2)
box(5.4, y1, "parse_spec", "text → generic PartSpec\nevery value traced to the text", LLM, w=3.0)
box(9.9, y1, "plan_assumptions", "one default per open item\n+ engineering sizing table", LLM, w=3.0)
box(14.4, y1, "ask_human", "one free-text reply\n--auto: accept the defaults", DET, w=2.8)
arrow((2.85, y1), (3.9, y1))
arrow((6.9, y1), (8.4, y1), "open items", ly=0.28)
arrow((11.4, y1), (13.0, y1))
arrow((14.4, y1 + H / 2), (5.4, y1 + H / 2), "answers appended to the spec, parsed again (max 2 rounds)", rad=0.22,
      ly=1.43)

# lane 2
y2, yr = 2.75, 0.55
box(1.75, y2, "derive_checks", "tests from the spec", DET, w=2.4)
box(5.0, y2, "generate", "CadQuery script\n+ drill() for holes", LLM, w=2.5)
box(8.3, y2, "execute", "AST screen → sandbox\n→ STEP, STL, metrics", DET, w=2.7)
box(11.7, y2, "verify", "checks · score · render\nkeep the best attempt", DET, w=2.7)
box(15.4, y2, "export", "model.step · model.stl\nrender.png · report.md", IO, w=2.8)
box(7.6, yr, "repair", "1st: edit · then: rewrite\nfrom the best attempt", LLM, w=2.9)
box(12.3, yr, "critique", "vision model reads the render\noptional: --vision-model", VIS, w=2.9, ls="--")
arrow((2.95, y2), (3.75, y2))
arrow((6.25, y2), (6.95, y2))
arrow((9.65, y2), (10.35, y2))
arrow((13.05, y2), (14.0, y2), "pass, or\nattempt limit", ly=0.82, color="#16a34a")
arrow((12.1, y2 - H / 2), (12.3, yr + H / 2), "fails, attempts left", lx=0.25, ly=0.05, color="#dc2626")
arrow((10.85, yr), (9.05, yr), "hints", ly=0.22, color="#9333ea")
arrow((11.0, y2 - H / 2), (8.6, yr + H / 2), "without\ncritique", lx=-0.15, ly=0.05, color="#dc2626")
arrow((7.6, yr + H / 2), (7.9, y2 - H / 2), "new code", lx=-0.7)
arrow((7.6, yr - H / 2), (15.4, y2 - H / 2), "same code again: stop early", rad=0.5, lx=0.3, ly=-1.6, dashed=True)

# parse -> checks
arrow((5.4, y1 - H / 2), (1.75, y2 + H / 2), "complete", rad=-0.15, lx=-0.35, ly=0.2, color="#16a34a")

# legend
for i, (name, c) in enumerate([("LLM call", LLM), ("deterministic Python", DET), ("input / output", IO),
                                ("vision model (optional)", VIS)]):
    x = (3.3, 5.7, 9.1, 12.0)[i]
    ax.add_patch(FancyBboxPatch((x, -2.38), 0.32, 0.26, boxstyle="round,pad=0.01,rounding_size=0.05",
                                fc=c[0], ec=c[1], lw=1.4))
    ax.text(x + 0.45, -2.25, name, va="center", fontsize=9.5, color="#3f3f46")

out = Path(__file__).with_name("pipeline.png")
fig.savefig(out, bbox_inches="tight", facecolor="white")
print(out)
