import cadquery as cq

PARAMS = {"t": 3.0, "width": 50.0, "top_len": 60.0, "height": 30.0, "flange_len": 20.0,
          "sensor_hole_d": 4.5, "n_sensor_holes": 4, "flange_hole_d": 5.5, "n_flange_holes": 4}


def build(p: dict = PARAMS) -> cq.Workplane:
    t, w, top, h, fl = p["t"], p["width"], p["top_len"], p["height"], p["flange_len"]
    L = top + 2 * fl
    pts = [(0, 0), (fl + t, 0), (fl + t, h - t), (fl + top - t, h - t), (fl + top - t, 0), (L, 0),
           (L, t), (fl + top, t), (fl + top, h), (fl, h), (fl, t), (0, t)]
    body = cq.Workplane("XZ").polyline(pts).close().extrude(w)
    bb = body.val().BoundingBox()
    yc = (bb.ymin + bb.ymax) / 2
    s = 0.6 * min(w, top - 2 * t)                       # sensor hole square
    sensor = [(fl + top / 2 + dx, yc + dy) for dx in (-s / 2, s / 2) for dy in (-s / 2, s / 2)]
    flange = [(x, yc + dy) for x in (fl / 2, L - fl / 2) for dy in (-w / 4, w / 4)]
    for (x, y) in sensor:
        body = body.cut(cq.Workplane().add(cq.Solid.makeCylinder(p["sensor_hole_d"] / 2, t + 2, cq.Vector(x, y, h - t - 1))))
    for (x, y) in flange:
        body = body.cut(cq.Workplane().add(cq.Solid.makeCylinder(p["flange_hole_d"] / 2, t + 2, cq.Vector(x, y, -1))))
    return body


result = build()
