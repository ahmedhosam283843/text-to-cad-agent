import cadquery as cq
import math

PARAMS = {
    "plate_thickness_mm": 40,          # nominal thickness of the plate
    "leg_length_mm": 80,               # length of each leg
    "leg_width_mm": 40,                # width of each leg
    "hole_diameter_mm": 6,             # diameter of each hole
    "hole_offset_from_corner_mm": 20,  # distance of first hole from the L‑corner
    "hole_spacing_mm": 40,             # distance between the two holes on a leg
}

def build(p: dict = PARAMS) -> cq.Workplane:
    T = p["plate_thickness_mm"]
    L = p["leg_length_mm"]
    W = p["leg_width_mm"]
    d = p["hole_diameter_mm"]
    off = p["hole_offset_from_corner_mm"]
    sp = p["hole_spacing_mm"]

    # Create the two legs as boxes that overlap in a 40x40 square.
    # Leg 1: horizontal, along +X from the corner
    leg1 = (cq.Workplane("XY")
            .box(L, W, T, centered=False)
            .translate((0, 0, 0)))

    # Leg 2: vertical, along +Y from the corner
    leg2 = (cq.Workplane("XY")
            .box(W, L, T, centered=False)
            .translate((0, 0, 0)))

    # Union the two legs into one solid
    body = leg1.union(leg2)

    # Holes in the horizontal leg (along X)
    # First hole
    x1 = off
    y1 = W / 2
    # Second hole
    x2 = off + sp
    y2 = W / 2

    # Holes in the vertical leg (along Y)
    # First hole
    x3 = W / 2
    y3 = off
    # Second hole
    x4 = W / 2
    y4 = off + sp

    # Perform all holes with drill()
    body = drill(body, d, [(x1, y1), (x2, y2), (x3, y3), (x4, y4)], "Z")

    return body

result = build()
