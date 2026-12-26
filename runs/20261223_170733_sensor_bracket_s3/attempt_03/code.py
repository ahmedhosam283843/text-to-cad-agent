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
    # create a plate centered at the origin
    plate = cq.Workplane("XY").box(L, W, T, centered=True)

    # positions of the holes relative to the plate center
    # central bore at the plate center
    bore_pos = (0, 0)
    # clearance hole is located on the same face, 0 mm offset from the center
    clearance_pos = (0, 0)

    # cut the holes after the plate is created
    plate = drill(plate, p["bore_diameter_mm"], [bore_pos], "Z")
    plate = drill(plate, p["clearance_hole_diameter_mm"], [clearance_pos], "Z")

    return plate

result = build()
