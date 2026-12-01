import cadquery as cq

PARAMS = {"od": 150.0, "thickness": 20.0, "bore_d": 65.0, "bolt_d": 15.0, "n_bolts": 5, "pcd": 120.0}


def build(p: dict = PARAMS) -> cq.Workplane:
    disc = cq.Workplane("XY").circle(p["od"] / 2).circle(p["bore_d"] / 2).extrude(p["thickness"])
    return (disc.faces(">Z").workplane()
            .polarArray(p["pcd"] / 2, 0, 360, int(p["n_bolts"]))
            .hole(p["bolt_d"]))


result = build()
