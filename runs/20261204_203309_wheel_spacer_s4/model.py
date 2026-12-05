import cadquery as cq
import math

PARAMS = {
    "disc_diameter": 150,
    "disc_thickness": 20,
    "center_bore_diameter": 65,
    "bolt_hole_diameter": 15,
    "bolt_circle_diameter": 129,
}

def build(p: dict = PARAMS) -> cq.Workplane:
    D, T, B, BH, BC = p["disc_diameter"], p["disc_thickness"], p["center_bore_diameter"], p["bolt_hole_diameter"], p["bolt_circle_diameter"]
    
    # Create the disc with a central bore
    disc = cq.Workplane("XY").circle(D / 2).extrude(T)
    bore = cq.Workplane("XY").circle(B / 2).extrude(T)
    body = disc.cut(bore)
    
    # Create the bolt holes
    bolt_points = circle_points(BC, 5)
    bolt_holes = cq.Workplane("XY").pushPoints(bolt_points).circle(BH / 2).extrude(T)
    body = body.cut(bolt_holes)
    
    # Ensure all holes are through the wall
    body = drill(body, BH, bolt_points, "Z")
    
    return body

result = build()
