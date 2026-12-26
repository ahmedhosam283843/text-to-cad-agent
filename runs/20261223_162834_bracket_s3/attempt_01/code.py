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
    T = p["plate_thickness_mm"]
    L = p["leg_length_mm"]
    W = p["leg_width_mm"]
    d = p["hole_diameter_mm"]
    offset = p["hole_offset_from_corner_mm"]
    spacing = p["hole_spacing_mm"]

    # Horizontal leg: along X, from (0,0) to (L,W)
    horiz = cq.Workplane("XY").box(L, W, T, centered=False)

    # Vertical leg: along Y, from (0,0) to (W,L)
    vert = cq.Workplane("XY").box(W, L, T, centered=False)

    # Union to form one solid
    body = horiz.union(vert)

    # Holes in horizontal leg: at (offset, W/2) and (offset+spacing, W/2)
    horiz_holes = [(offset, W/2), (offset + spacing, W/2)]

    # Holes in vertical leg: at (W/2, offset) and (W/2, offset+spacing)
    vert_holes = [(W/2, offset), (W/2, offset + spacing)]

    # Drill all holes (through the full thickness)
    body = drill(body, d, horiz_holes, "Z")
    body = drill(body, d, vert_holes, "Z")

    return body

result = build()
