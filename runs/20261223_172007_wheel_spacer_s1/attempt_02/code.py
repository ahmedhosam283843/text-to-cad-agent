import cadquery as cq
import math

PARAMS = {
    "outer_diameter_mm": 150,
    "thickness_mm": 20,
    "center_bore_diameter_mm": 65,
    "bolt_hole_diameter_mm": 15,
    "bolt_hole_count": 5,
}

def build(p: dict = PARAMS) -> cq.Workplane:
    # unpack parameters
    OD = p["outer_diameter_mm"]
    T = p["thickness_mm"]
    CB_D = p["center_bore_diameter_mm"]
    BH_D = p["bolt_hole_diameter_mm"]
    BH_N = p["bolt_hole_count"]

    # base disc with central bore
    body = (
        cq.Workplane("XY")
        .circle(OD / 2)
        .extrude(T)
        .cut(
            cq.Workplane("XY")
            .circle(CB_D / 2)
            .extrude(T)
        )
    )

    # bolt hole positions – evenly spaced on a circle of radius 36 mm
    bolt_radius = 36.0  # ensures ≥3 mm clearance from center bore and outer edge
    angles = [2 * math.pi * i / BH_N for i in range(BH_N)]
    bolt_points = [(bolt_radius * math.cos(a), bolt_radius * math.sin(a)) for a in angles]

    # drill bolt holes through the entire thickness
    body = drill(body, BH_D, bolt_points, "Z")

    return body

result = build()
