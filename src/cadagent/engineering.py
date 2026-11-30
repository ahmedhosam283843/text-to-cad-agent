"""Deterministic engineering calculator used as a tool by the agent.

Deliberately simple hand-calc models (the kind you would do on paper before CAD):
a part that carries an item is treated as a cantilever with the item's mass at the tip.
"""
from __future__ import annotations

import math

MATERIALS = {
    # name: (E [MPa], yield [MPa], density [g/mm^3])
    "Al 6061-T6": (69_000.0, 276.0, 2.70e-3),
    "S235 steel": (210_000.0, 235.0, 7.85e-3),
    "AISI 304": (193_000.0, 215.0, 8.00e-3),
    "ABS": (2_300.0, 40.0, 1.05e-3),
    "PLA": (3_500.0, 50.0, 1.24e-3),
}
DEFAULT_MATERIAL = "Al 6061-T6"
# free-text material -> table entry (first match wins, so "stainless" comes before "steel")
_KEYWORDS = [("alu", "Al 6061-T6"), ("stainless", "AISI 304"), ("304", "AISI 304"), ("steel", "S235 steel"),
             ("abs", "ABS"), ("pla", "PLA")]
STANDARD_GAUGES_MM = [1.0, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 6.0]
G = 9.81

# Design criteria for anything that carries a load
F_MIN_HZ = 100.0     # first natural frequency, clear of typical vehicle/machine vibration
SF_MIN = 2.0         # safety factor against yield at the design load
F_MARGIN = 1.25      # sizing margin on f1: real bolted joints are not a perfectly rigid clamp


def material_key(material: str | None) -> str:
    """Map an exact table name or a free-text material description to a MATERIALS key."""
    if material in MATERIALS:
        return material
    m = (material or "").lower()
    for key, name in _KEYWORDS:
        if key in m:
            return name
    return DEFAULT_MATERIAL


def density(material: str | None) -> float:
    """Density in g/mm^3."""
    return MATERIALS[material_key(material)][2]


def cantilever(mass_kg: float, arm_mm: float, width_mm: float, t_mm: float,
               material: str = DEFAULT_MATERIAL, g_load: float = 10.0) -> dict:
    """Mass at the tip of a rectangular cantilever of thickness t and width b."""
    E, sy, _ = MATERIALS[material_key(material)]
    I = width_mm * t_mm**3 / 12.0                      # mm^4
    k = 3 * E * I / arm_mm**3                          # N/mm
    f1 = math.sqrt(k * 1000.0 / mass_kg) / (2 * math.pi)  # N/mm -> N/m
    F = mass_kg * G * g_load                           # N
    sigma = F * arm_mm * (t_mm / 2) / I                # MPa
    return {
        "material": material_key(material), "t_mm": t_mm, "arm_mm": arm_mm, "width_mm": width_mm,
        "stiffness_N_per_mm": round(k, 1), "f1_Hz": round(f1, 1),
        "design_load_N": round(F, 1), "stress_MPa": round(sigma, 1),
        "safety_factor": round(sy / sigma, 2) if sigma > 0 else float("inf"),
    }


def size_thickness(mass_kg: float, arm_mm: float, width_mm: float, *, f_min_hz: float = F_MIN_HZ,
                   sf_min: float = SF_MIN, material: str = DEFAULT_MATERIAL, g_load: float = 10.0,
                   f_margin: float = F_MARGIN) -> dict:
    """Smallest standard gauge that meets both stiffness (f1 >= f_margin * f_min) and strength (SF)."""
    table = [cantilever(mass_kg, arm_mm, width_mm, t, material, g_load) for t in STANDARD_GAUGES_MM]
    criteria = {"f_min_hz": f_min_hz, "f_margin": f_margin, "sf_min": sf_min, "g_load": g_load}
    for row in table:
        if row["f1_Hz"] >= f_margin * f_min_hz and row["safety_factor"] >= sf_min:
            return {"chosen": row, "table": table, "criteria": criteria}
    return {"chosen": table[-1], "table": table, "criteria": criteria, "warning": "no standard gauge met the criteria"}


def sizing_grid(mass_kg: float, material: str | None = None, g_load: float = 10.0,
                arms=(20.0, 30.0, 50.0), widths=(30.0, 50.0)) -> str:
    """Required thickness for a few lever arms / widths, as text for the planning LLM."""
    rows = []
    for a in arms:
        for w in widths:
            c = size_thickness(mass_kg, a, w, material=material_key(material), g_load=g_load)["chosen"]
            rows.append(f"  arm {a:g} mm, width {w:g} mm -> t >= {c['t_mm']} mm (f1 {c['f1_Hz']} Hz, SF {c['safety_factor']})")
    return (f"Engineering calculation (cantilever, {mass_kg} kg at the tip, {material_key(material)}, {g_load:g} g "
            f"design load, criteria f1 >= {F_MARGIN} x {F_MIN_HZ:g} Hz and SF >= {SF_MIN:g}):\n" + "\n".join(rows))
