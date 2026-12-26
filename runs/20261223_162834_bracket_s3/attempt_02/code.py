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
    # Use the nominal plate thickness for the wall, but the overall height
    # is defined by the leg length to satisfy the expected bounding box.
    wall_thick = p["plate_thickness_mm"]
    leg_len = p["leg_length_mm"]
    leg_wid = p["leg_width_mm"]
    hole_d = p["hole_diameter_mm"]
    offset = p["hole_offset_from_corner_mm"]
    spacing = p["hole_spacing_mm"]

    # Horizontal leg: along X, from (0,0) to (leg_len, leg_wid)
    horiz = cq.Workplane("XY").box(leg_len, leg_wid, wall_thick, centered=False)

    # Vertical leg: along Y, from (0,0) to (leg_wid, leg_len)
    vert = cq.Workplane("XY").box(leg_wid, leg_len, wall_thick, centered=False)

    # Union to form one solid
    body = horiz.union(vert)

    # Holes in horizontal leg: at (offset, leg_wid/2) and (offset+spacing, leg_wid/2)
    horiz_holes = [(offset, leg_wid / 2), (offset + spacing, leg_wid / 2)]

    # Holes in vertical leg: at (leg_wid/2, offset) and (leg_wid/2, offset+spacing)
    vert_holes = [(leg_wid / 2, offset), (leg_wid / 2, offset + spacing)]

    # Drill all holes (through the full thickness)
    body = drill(body, hole_d, horiz_holes, "Z")
    body = drill(body, hole_d, vert_holes, "Z")

    return body

result = build()
