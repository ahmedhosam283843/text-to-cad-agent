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

    # Base plate: corner at origin, spans x 0..L, y 0..W, z 0..T
    plate = cq.Workplane("XY").box(L, W, T, centered=False)

    # Central bore: through the entire thickness
    bore = (cq.Workplane("XY")
            .center(bore_x, bore_y)
            .circle(bore_d / 2)
            .extrude(T + 1))  # +1 to ensure full cut

    # Clearance hole for M4 fastener
    clear = (cq.Workplane("XY")
             .center(bore_x, bore_y)
             .circle(clear_d / 2)
             .extrude(T + 1))

    body = plate.union(bore).union(clear)

    # Make sure holes are through the whole thickness
    body = drill(body, bore_d, [(bore_x, bore_y)], "Z")
    body = drill(body, clear_d, [(bore_x, bore_y)], "Z")

    return body

result = build()
