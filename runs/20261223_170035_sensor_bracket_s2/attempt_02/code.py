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
    # Create the plate with corner at origin, spans 0..L in X, 0..W in Y, 0..T in Z
    plate = cq.Workplane("XY").box(L, W, T, centered=False)
    # Drill the central bore (through the entire thickness)
    bore_d = p["bore_diameter_mm"]
    bore_x = p["bore_offset_x_mm"]
    bore_y = p["bore_offset_y_mm"]
    plate = drill(plate, bore_d, [(bore_x, bore_y)], "Z")
    # Drill the clearance hole (also through the thickness)
    clear_d = p["clearance_hole_diameter_mm"]
    plate = drill(plate, clear_d, [(bore_x, bore_y)], "Z")
    return plate

result = build()
