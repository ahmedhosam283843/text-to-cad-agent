import cadquery as cq
import math

PARAMS = {
    "plate_thickness": 5,
    "horizontal_leg_length": 40,
    "vertical_leg_length": 80,
    "leg_width": 40,
    "hole_diameter": 6,
}

def build(p: dict = PARAMS) -> cq.Workplane:
    L, W, T, hole_d = p["horizontal_leg_length"], p["vertical_leg_length"], p["plate_thickness"], p["hole_diameter"]
    # Base plate
    base = cq.Workplane("XY").box(L, W, T, centered=False)
    # Horizontal leg
    horizontal_leg = cq.Workplane("XY").box(L, p["leg_width"], T, centered=False).translate((0, 0, T))
    # Vertical leg
    vertical_leg = cq.Workplane("XZ").box(p["leg_width"], W, T, centered=False).translate((L, 0, T))
    # Combine the base and legs
    body = base.union(horizontal_leg).union(vertical_leg)
    # Holes in the horizontal leg
    holes_horizontal = circle_points(hole_d, 20)
    body = drill(body, hole_d, [(x, W / 2 - T / 2) for x in holes_horizontal], "Z")
    # Holes in the vertical leg
    holes_vertical = circle_points(hole_d, 20)
    body = drill(body, hole_d, [(L / 2 - T / 2, y) for y in holes_vertical], "Z")
    return body

def circle_points(diameter, num_points):
    radius = diameter / 2
    angle_step = 2 * math.pi / num_points
    points = [(radius * math.cos(i * angle_step), radius * math.sin(i * angle_step)) for i in range(num_points)]
    return points

result = build()
