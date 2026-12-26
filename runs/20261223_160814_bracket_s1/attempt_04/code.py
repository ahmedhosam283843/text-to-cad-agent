import cadquery as cq
import math

PARAMS = {
    "plate_thickness_mm": 5,
    "leg_length_mm": 80,
    "leg_width_mm": 40,
    "hole_diameter_mm": 6,
    "hole_offset_from_corner_mm": 20,
    "hole_spacing_mm": 40,
}

def build(p: dict = PARAMS) -> cq.Workplane:
    # Dimensions
    t = p["plate_thickness_mm"]
    L = p["leg_length_mm"]
    W = p["leg_width_mm"]
    d = p["hole_diameter_mm"]
    o = p["hole_offset_from_corner_mm"]
    s = p["hole_spacing_mm"]

    # Build the two legs as boxes and union them into one solid
    # Leg 1: horizontal along X, centered at Y = W/2
    leg1 = (
        cq.Workplane("XY")
        .box(L, W, t, centered=False)
        .translate((0, 0, 0))
    )
    # Leg 2: vertical along Y, centered at X = W/2
    leg2 = (
        cq.Workplane("XY")
        .box(W, L, t, centered=False)
        .translate((0, 0, 0))
    )
    body = leg1.union(leg2)

    # Holes in horizontal leg
    body = drill(
        body,
        d,
        [(o, W / 2), (o + s, W / 2)],
        "Z",
    )
    # Holes in vertical leg
    body = drill(
        body,
        d,
        [(W / 2, o), (W / 2, o + s)],
        "Z",
    )
    return body

result = build()
