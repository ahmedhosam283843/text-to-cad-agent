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
    D = p["hole_diameter"]
    O1 = p["hole_offset_1"]
    O2 = p["hole_offset_2"]

    # Main L‑shaped plate: start with a 80 × 40 rectangle and cut a 40 × 40 square from one corner
    plate = (
        cq.Workplane("XY")
        .box(L, W, T, centered=False)            # full rectangle 80×40×5
        .cut(
            cq.Workplane("XY")
            .box(W, W, T, centered=False)        # 40×40×5 square to cut out
            .translate((0, 0, 0))                # corner at origin
        )
    )

    # Hole positions – all measured from the L‑corner at the origin
    holes = [
        (O1, O1),          # leg1 (horizontal) – first hole
        (O2, O1),          # leg1 – second hole
        (O1, O1),          # leg2 (vertical) – first hole
        (O1, O2),          # leg2 – second hole
    ]

    # Remove the holes – drill through the full thickness
    plate = drill(plate, D, holes, "Z")

    return plate

result = build()
