import cadquery as cq
import math

PARAMS = {
    "length_mm": 100,
    "width_mm": 50,
    "thickness_mm": 2.5,
    "bore_diameter_mm": 10,
    "bore_offset_x_mm": 45,
    "bore_offset_y_mm": 25,
    "clearance_hole_diameter_mm": 4.5,
}

def build(p: dict = PARAMS) -> cq.Workplane:
    L = p["length_mm"]
    W = p["width_mm"]
    T = p["thickness_mm"]
    # create plate with corner at origin, spans 0..L, 0..W, 0..T
    plate = cq.Workplane("XY").box(L, W, T, centered=False)
    # drill central bore
    plate = drill(plate, p["bore_diameter_mm"], [(p["bore_offset_x_mm"], p["bore_offset_y_mm"])], "Z")
    # drill clearance hole for M4 fastener at same location
    plate = drill(plate, p["clearance_hole_diameter_mm"], [(p["bore_offset_x_mm"], p["bore_offset_y_mm"])], "Z")
    return plate

result = build()
