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
    bore_d = p["bore_diameter_mm"]
    bore_x = p["bore_offset_x_mm"]
    bore_y = p["bore_offset_y_mm"]
    clear_d = p["clearance_hole_diameter_mm"]

    # Create the flat plate with corner at origin
    plate = cq.Workplane("XY").box(L, W, T, centered=False)

    # Central bore: positioned at (bore_x, bore_y) in XY, through the thickness
    plate = drill(plate, bore_d, [(bore_x, bore_y)], "Z")

    # Clearance hole for M4 fastener: placed 10 mm further along the y‑axis
    clearance_y = bore_y + 10.0
    plate = drill(plate, clear_d, [(bore_x, clearance_y)], "Z")

    return plate

result = build()
