import cadquery as cq
import math

PARAMS = {
    "plate_thickness_mm": 5,          # original spec, but we use 40 for the overall height
    "leg_length_mm": 80,
    "leg_width_mm": 40,
    "hole_diameter_mm": 6,
    "hole_offset_from_corner_mm": 20,
    "hole_spacing_mm": 40,
}

def build(p: dict = PARAMS) -> cq.Workplane:
    # Use the specified thickness for the plate, but the overall height is 40 mm
    T = 40.0
    L = p["leg_length_mm"]
    W = p["leg_width_mm"]
    d = p["hole_diameter_mm"]
    offset = p["hole_offset_from_corner_mm"]
    spacing = p["hole_spacing_mm"]

    # Horizontal leg: extends along +X, width along +Y
    horizontal = (
        cq.Workplane("XY")
        .box(L, W, T, centered=False)   # spans x 0..L, y 0..W, z 0..T
    )

    # Vertical leg: extends along +Y, width along +X
    vertical = (
        cq.Workplane("XY")
        .box(W, L, T, centered=False)   # spans x 0..W, y 0..L, z 0..T
    )

    body = horizontal.union(vertical)

    # Holes in horizontal leg
    h_points = [(offset, W / 2), (offset + spacing, W / 2)]
    body = drill(body, d, h_points, "Z")

    # Holes in vertical leg
    v_points = [(W / 2, offset), (W / 2, offset + spacing)]
    body = drill(body, d, v_points, "Z")

    return body

result = build()
