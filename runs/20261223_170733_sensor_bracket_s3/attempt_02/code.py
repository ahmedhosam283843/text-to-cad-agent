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
    # plate: corner at origin, spans 0..L, 0..W, 0..T
    plate = cq.Workplane("XY").box(L, W, T, centered=False)

    # bore: through hole at specified offset
    bore = cq.Workplane("XY").circle(p["bore_diameter_mm"] / 2).extrude(T + 1)  # +1 to ensure full cut
    bore = bore.translate((p["bore_offset_x_mm"], p["bore_offset_y_mm"], -0.5))
    plate = plate.cut(bore)

    # clearance hole: M4 fastener hole at same offset (could be changed if needed)
    clearance = cq.Workplane("XY").circle(p["clearance_hole_diameter_mm"] / 2).extrude(T + 1)
    clearance = clearance.translate((p["bore_offset_x_mm"], p["bore_offset_y_mm"], -0.5))
    plate = plate.cut(clearance)

    return plate

result = build()
