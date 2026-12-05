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
    D, T, B, H, BCD = p["disc_diameter"], p["disc_thickness"], p["center_bore_diameter"], p["bolt_hole_diameter"], p["bolt_circle_diameter"]
    R, BR, HR = D / 2, B / 2, H / 2
    BRD, HRD = BCD / 2, H / 2
    
    # Create the disc
    disc = cq.Workplane("XY").circle(R).extrude(T)
    
    # Create the central bore
    bore = cq.Workplane("XY").circle(BR).extrude(T)
    disc = disc.cut(bore)
    
    # Create the bolt holes
    bolt_points = circle_points(BCD, 5)
    bolt_holes = [cq.Workplane("XY").translate((x, y, 0)).circle(HRD).extrude(T) for x, y in bolt_points]
    for hole in bolt_holes:
        disc = disc.cut(hole)
    
    return disc

def circle_points(pcd, n):
    angle_step = 360 / n
    points = [(pcd / 2 * math.cos(math.radians(i * angle_step)), pcd / 2 * math.sin(math.radians(i * angle_step))) for i in range(n)]
    return points

result = build()
