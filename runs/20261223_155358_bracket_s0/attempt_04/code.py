import cadquery as cq
import math

PARAMS = {
    "plate_thickness": 5,
    "leg_length": 80,
    "leg_width": 40,
    "hole_diameter": 6,
    "hole_offset_1": 20,
    "hole_offset_2": 60,
}

def build(p: dict = PARAMS) -> cq.Workplane:
    T = p["plate_thickness"]
    L = p["leg_length"]
    W = p["leg_width"]
    d = p["hole_diameter"]
    o1 = p["hole_offset_1"]
    o2 = p["hole_offset_2"]

    # L‑shaped profile: start with a rectangle 80×40 and cut a 40×40 square from one corner
    profile = (
        cq.Workplane("XY")
        .rect(L, W)
        .extrude(T)
    )
    cut = (
        cq.Workplane("XY")
        .rect(W, W)
        .extrude(T)
        .translate((0, 0, 0))
    )
    body = profile.cut(cut)

    # Holes: two on each leg, positioned from the common corner
    # Leg along +X (horizontal leg)
    body = drill(body, d, [(o1, W / 2), (o2, W / 2)], "Z")
    # Leg along +Y (vertical leg)
    body = drill(body, d, [(W / 2, o1), (W / 2, o2)], "Z")

    return body

result = build()
