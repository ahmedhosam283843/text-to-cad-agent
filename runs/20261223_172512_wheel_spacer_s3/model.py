import cadquery as cq, math

PARAMS = {
    "diameter": 150,
    "thickness": 20,
    "center_bore_diameter": 65,
    "bolt_hole_diameter": 15,
    "bolt_hole_radius": 45,
    "bolt_hole_pcd": 90,
}

def build(p: dict = PARAMS) -> cq.Workplane:
    dia = p["diameter"]
    thk = p["thickness"]
    center_bore = p["center_bore_diameter"]
    bolt_d = p["bolt_hole_diameter"]
    bolt_pcd = p["bolt_hole_pcd"]

    # Base disc, centered at the origin
    body = cq.Workplane("XY").box(dia, dia, thk, centered=True)

    # Center bore
    body = drill(body, center_bore, [(0, 0)], "Z")

    # Bolt holes: 5 equally spaced on a circle of diameter bolt_pcd
    bolt_points = circle_points(bolt_pcd, 5)
    body = drill(body, bolt_d, bolt_points, "Z")

    return body

result = build()
