import cadquery as cq

PARAMS = {"leg_a": 80.0, "leg_b": 40.0, "width": 40.0, "t": 5.0, "hole_d": 6.0, "holes_per_leg": 2}


def build(p: dict = PARAMS) -> cq.Workplane:
    a, b, w, t, d = p["leg_a"], p["leg_b"], p["width"], p["t"], p["hole_d"]
    # L profile in the XZ plane, outside dimensions a (along X) and b (along Z)
    pts = [(0, 0), (a, 0), (a, t), (t, t), (t, b), (0, b)]
    body = cq.Workplane("XZ").polyline(pts).close().extrude(w)
    bb = body.val().BoundingBox()
    yc = (bb.ymin + bb.ymax) / 2
    n = int(p["holes_per_leg"])
    for i in range(1, n + 1):
        x = t + (a - t) * i / (n + 1)          # holes in horizontal leg, drilled along Z
        body = body.cut(cq.Workplane().add(cq.Solid.makeCylinder(d / 2, t + 2, cq.Vector(x, yc, -1), cq.Vector(0, 0, 1))))
        z = t + (b - t) * i / (n + 1)          # holes in vertical leg, drilled along X
        body = body.cut(cq.Workplane().add(cq.Solid.makeCylinder(d / 2, t + 2, cq.Vector(-1, yc, z), cq.Vector(1, 0, 0))))
    return body


result = build()
