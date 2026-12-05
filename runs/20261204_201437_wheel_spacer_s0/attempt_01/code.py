import cadquery as cq
import math

PARAMS = {
    "disc_diameter": 150,
    "disc_thickness": 20,
    "center_bore_diameter": 65,
    "bolt_hole_diameter": 15,
    "bolt_circle_diameter": 129
}

def build(p: dict = PARAMS) -> cq.Workplane:
    D, T, B, H, C = p["disc_diameter"], p["disc_thickness"], p["center_bore_diameter"], p["bolt_hole_diameter"], p["bolt_circle_diameter"]
    
    # Create the disc
    disc = cq.Workplane("XY").circle(D / 2).extrude(T)
    
    # Create the center bore
    center_bore = cq.Workplane("XY").circle(B / 2).extrude(T)
    
    # Create the bolt holes
    bolt_points = circle_points(C / 2, 5)
    bolt_holes = cq.Workplane("XY").pushPoints(bolt_points).circle(H / 2).extrude(T)
    
    # Combine the parts
    body = disc.cut(center_bore).cut(bolt_holes)
    
    # Drill the holes
    body = drill(body, H, bolt_points, "Z")
    body = drill(body, B, [(0, 0)], "Z")
    
    return body

result = build()
