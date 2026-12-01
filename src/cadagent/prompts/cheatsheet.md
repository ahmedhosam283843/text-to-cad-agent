## CadQuery cheat sheet (only use calls listed here)
```
import cadquery as cq, math
wp = cq.Workplane("XY")            # planes: "XY" (normal +Z), "XZ" (normal -Y), "YZ" (normal +X)
wp.box(L, W, H)                    # CENTERED on the origin by default
wp.box(L, W, H, centered=False)    # corner at origin, spans 0..L, 0..W, 0..H
wp.circle(r)                       # RADIUS
wp.rect(L, W)                      # centered rectangle
wp.polyline([(x0,y0),(x1,y1),...]).close()   # closed 2D outline in the workplane
.extrude(d)                        # extrude the closed 2D sketch along the plane normal by d
wp.circle(R).circle(r).extrude(h)  # two concentric circles -> ring/tube
a.union(b)   a.cut(b)   a.intersect(b)     # booleans between Workplanes
.translate((dx, dy, dz))   .rotate((0,0,0), (0,0,1), angle_deg)
.faces(">Z").workplane()           # new sketch plane on the top face (">X", "<Y", ... also work)
.pushPoints([(x1,y1),(x2,y2)])     # put points in the current workplane (local 2D coords)
.polarArray(radius, 0, 360, n)     # n points on a circle of RADIUS radius (= PCD/2)
.hole(d)                           # through hole of DIAMETER d at every pushed point
.hole(d, depth)                    # blind hole
cq.Solid.makeCylinder(r, h, cq.Vector(x,y,z), cq.Vector(dx,dy,dz))  # cylinder, base at (x,y,z), along dir
body.cut(cq.Workplane().add(cyl))  # cut an explicit solid
body.val().BoundingBox()           # .xmin .xmax .ymin .ymax .zmin .zmax .xlen .ylen .zlen
```
Reliable recipe for holes at known 3D positions: make a cylinder with `cq.Solid.makeCylinder` that starts
1 mm outside the material and is 2 mm longer than the wall, then `body = body.cut(cq.Workplane().add(cyl))`.

## Pitfalls
- `circle(r)` takes a RADIUS; `hole(d)` takes a DIAMETER; `polarArray(radius, ...)` takes a RADIUS (PCD/2).
- `box()` is centered unless `centered=False`. Know where your origin is before placing holes.
- All pieces must form ONE solid: overlap them and `union`; never return two separate bodies.
- Holes must go through the full wall thickness and stay fully inside the material (>= 3 mm from edges).
- An "XZ" workplane sketch extruded by d occupies y in [-d, 0]. Use BoundingBox() if unsure.
- Do not use fillet/chamfer/shell/loft/sweep unless the spec asks for them.
- Never use any import other than cadquery, math, numpy. No file I/O, no show_object.
