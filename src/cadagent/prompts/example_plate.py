# EXAMPLE SPEC: "T-shaped stand: base plate 120 x 80 x 10 mm with four 9 mm holes 15 mm from the
# edges; a 10 mm thick, 60 mm tall rib standing in the middle along the long side, with one 12 mm hole
# drilled horizontally through the rib, 40 mm above the base."
import cadquery as cq
import math

PARAMS = {
    "base_l": 120.0, "base_w": 80.0, "base_t": 10.0,
    "corner_hole_d": 9.0, "edge_dist": 15.0,
    "rib_t": 10.0, "rib_h": 60.0, "rib_hole_d": 12.0, "rib_hole_z": 40.0,
}


def build(p: dict = PARAMS) -> cq.Workplane:
    L, W, T = p["base_l"], p["base_w"], p["base_t"]
    # base: corner at the origin -> spans x 0..L, y 0..W, z 0..T
    base = cq.Workplane("XY").box(L, W, T, centered=False)
    e = p["edge_dist"]
    corners = [(e, e), (L - e, e), (e, W - e), (L - e, W - e)]
    for (x, y) in corners:   # vertical through holes: start 1 mm below, 2 mm longer than the plate
        cyl = cq.Solid.makeCylinder(p["corner_hole_d"] / 2, T + 2, cq.Vector(x, y, -1), cq.Vector(0, 0, 1))
        base = base.cut(cq.Workplane().add(cyl))
    # rib: overlaps the base by 1 mm so the union is ONE solid
    rib = (cq.Workplane("XY").box(L, p["rib_t"], p["rib_h"] + 1, centered=False)
           .translate((0, W / 2 - p["rib_t"] / 2, T - 1)))
    body = base.union(rib)
    # horizontal hole through the rib, drilled along Y
    cyl = cq.Solid.makeCylinder(p["rib_hole_d"] / 2, p["rib_t"] + 2,
                                cq.Vector(L / 2, W / 2 - p["rib_t"] / 2 - 1, T + p["rib_hole_z"]),
                                cq.Vector(0, 1, 0))
    return body.cut(cq.Workplane().add(cyl))


result = build()
