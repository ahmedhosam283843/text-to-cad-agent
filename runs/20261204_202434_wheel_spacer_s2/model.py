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
    D, T, B, H, BC = p["disc_diameter"], p["disc_thickness"], p["center_bore_diameter"], p["bolt_hole_diameter"], p["bolt_circle_diameter"]
    
    # Create the disc
    disc = cq.Workplane("XY").circle(D / 2).extrude(T)
    
    # Create the center bore
    center_bore = cq.Workplane("XY").circle(B / 2).extrude(T)
    disc = disc.cut(center_bore)
    
    # Create the bolt holes
    bolt_points = circle_points(BC, 5)
    bolt_holes = [cq.Workplane("XY").circle(H / 2).extrude(T) for _ in bolt_points]
    for hole in bolt_holes:
        disc = disc.cut(hole.translate((p["disc_diameter"] / 2 - BC / 2, 0, 0)))
    
    # Drill the holes through the disc
    disc = drill(disc, H, bolt_points, "Z")
    
    return disc

result = build()
