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

    # Create the flat plate with corner at the origin
    plate = cq.Workplane("XY").box(L, W, T, centered=False)

    # Drill the central bore (through the entire thickness)
    plate = drill(plate, bore_d, [(bore_x, bore_y)], "Z")

    # Drill the clearance hole for the M4 fastener (through the entire thickness)
    plate = drill(plate, clear_d, [(bore_x, bore_y)], "Z")

    return plate

result = build()
