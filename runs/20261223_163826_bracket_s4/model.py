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

    # horizontal leg: extends along +X, width along +Y
    horizontal = (
        cq.Workplane("XY")
        .box(L, W, T, centered=False)   # spans x 0..L, y 0..W, z 0..T
    )

    # vertical leg: extends along +Y, width along +X
    vertical = (
        cq.Workplane("XY")
        .box(W, L, T, centered=False)   # spans x 0..W, y 0..L, z 0..T
    )

    body = horizontal.union(vertical)

    # holes in horizontal leg
    h_points = [(offset, W / 2), (offset + spacing, W / 2)]
    body = drill(body, d, h_points, "Z")

    # holes in vertical leg
    v_points = [(W / 2, offset), (W / 2, offset + spacing)]
    body = drill(body, d, v_points, "Z")

    return body

result = build()
