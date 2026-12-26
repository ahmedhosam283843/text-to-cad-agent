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
    t = p["plate_thickness"]
    L = p["leg_length"]
    W = p["leg_width"]
    d = p["hole_diameter"]
    o1 = p["hole_offset_1"]
    o2 = p["hole_offset_2"]

    # Base L‑shape: a 80 × 40 rectangle with a 40 × 40 square cut out from the far end
    base = (
        cq.Workplane("XY")
        .box(L, W, t, centered=False)          # 80 × 40 × 5 plate
        .cut(
            cq.Workplane("XY")
            .box(W, W, t, centered=False)      # 40 × 40 × 5 square
            .translate((L - W, 0, 0))          # positioned at the far end of the long leg
        )
    )

    # Holes on the long leg (x direction)
    holes_long = [
        (o1, 0),   # 20 mm from corner
        (o2, 0),   # 60 mm from corner
    ]

    # Holes on the short leg (y direction)
    holes_short = [
        (0, o1),   # 20 mm from corner
        (0, o2),   # 60 mm from corner
    ]

    # Combine all hole positions
    hole_positions = holes_long + holes_short

    # Drill all holes through the thickness
    body = drill(base, d, hole_positions, "Z")

    return body

result = build()
