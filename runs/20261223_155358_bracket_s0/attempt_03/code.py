import cadquery as cq
import math

PARAMS = {
    "plate_thickness": 5,
    "leg_length": 80,
    "leg_width": 40,
    "hole_diameter": 6,
    "hole_offset_1": 20,
    "hole_offset_2": 60,
}

def build(p: dict = PARAMS) -> cq.Workplane:
    T = p["plate_thickness"]
    L = p["leg_length"]
    W = p["leg_width"]
    d = p["hole_diameter"]
    o1 = p["hole_offset_1"]
    o2 = p["hole_offset_2"]

    # Main L‑shaped plate: start with a 80×40×5 plate
    plate = cq.Workplane("XY").box(L, W, T, centered=False)

    # Cut out the missing 40×40 corner to form the L shape
    corner = cq.Workplane("XY").box(W, W, T, centered=False).translate((L - W, 0, 0))
    plate = plate.cut(corner)

    # Holes on the long leg (along X)
    plate = drill(plate, d, [(o1, W/2), (o2, W/2)], "Z")

    # Holes on the short leg (along Y)
    plate = drill(plate, d, [(W/2, o1), (W/2, o2)], "Z")

    return plate

result = build()
