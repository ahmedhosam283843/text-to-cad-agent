"""Draws the README animations from real run folders:  python docs/make_visuals.py

demo.gif     one run, attempt by attempt: what was measured, what the repair changed
results.gif  the final part of every run in results/results.csv, coloured by outcome
"""
from __future__ import annotations

import csv
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import trimesh
import vtk
from PIL import Image, ImageDraw, ImageFont
from vtk.util import numpy_support as vnp

DOCS = Path(__file__).resolve().parent
ROOT = DOCS.parent
DEMO_RUN = ROOT / "runs/20261223_171737_wheel_spacer_s0"

BG, GRID, PANEL, LINE = "#0d1b2a", "#13263a", "#112336", "#27415c"
TEXT, MUTED = "#e6edf3", "#8fa6bd"
OK, BAD, WARN = "#3fb950", "#f85149", "#e3b341"
STEEL, RED = (186, 204, 224), (248, 81, 73)
W = 880                                                          # layout width; everything is drawn S times larger
S = 1.5


def font(size: int, bold: bool = False, mono: bool = False) -> ImageFont.FreeTypeFont:
    names = (["consola.ttf", "DejaVuSansMono.ttf"] if mono else
             ["segoeuib.ttf", "DejaVuSans-Bold.ttf"] if bold else ["segoeui.ttf", "DejaVuSans.ttf"])
    for n in names:
        try:
            return ImageFont.truetype(n, round(size * S))
        except OSError:
            continue
    return ImageFont.load_default(round(size * S))


# ------------------------------------------------------------------ 3D
class Turntable:
    """A lit, shaded part with its sharp edges drawn, seen from a camera that circles it."""

    def __init__(self, stl: Path, size: tuple[int, int], span: float, red_faces=None, elevation: float = 35):
        mesh = trimesh.load_mesh(str(stl))
        self.center, self.elev = mesh.bounds.mean(0), np.radians(elevation)
        self.size = size = (round(size[0] * S), round(size[1] * S))
        poly = vtk.vtkPolyData()
        pts = vtk.vtkPoints()
        pts.SetData(vnp.numpy_to_vtk(np.asarray(mesh.vertices, float), deep=True))
        cells = vtk.vtkCellArray()
        ids = np.c_[np.full(len(mesh.faces), 3), mesh.faces].astype(np.int64).ravel()
        cells.ImportLegacyFormat(vnp.numpy_to_vtkIdTypeArray(ids, deep=True))
        poly.SetPoints(pts)
        poly.SetPolys(cells)
        rgb = np.tile(np.array(STEEL, np.uint8), (len(mesh.faces), 1))
        if red_faces is not None:
            rgb[red_faces(mesh)] = RED
        colors = vnp.numpy_to_vtk(rgb, deep=True)
        poly.GetCellData().SetScalars(colors)

        normals = vtk.vtkPolyDataNormals()
        normals.SetInputData(poly)
        normals.SetFeatureAngle(25)
        surface = vtk.vtkPolyDataMapper()
        surface.SetInputConnection(normals.GetOutputPort())
        body = vtk.vtkActor()
        body.SetMapper(surface)
        p = body.GetProperty()
        p.SetInterpolationToPhong()
        p.SetAmbient(0.3), p.SetDiffuse(0.72), p.SetSpecular(0.2), p.SetSpecularPower(25)

        edges = vtk.vtkFeatureEdges()
        edges.SetInputData(poly)
        edges.SetFeatureAngle(25)
        edges.BoundaryEdgesOff(), edges.NonManifoldEdgesOff(), edges.ColoringOff()
        em = vtk.vtkPolyDataMapper()
        em.SetInputConnection(edges.GetOutputPort())
        em.ScalarVisibilityOff()
        em.SetResolveCoincidentTopologyToPolygonOffset()
        lines = vtk.vtkActor()
        lines.SetMapper(em)
        lines.GetProperty().SetColor(0.05, 0.1, 0.17)
        lines.GetProperty().SetLineWidth(3)

        self.ren = vtk.vtkRenderer()
        self.ren.SetBackgroundAlpha(0)
        self.ren.AddActor(body), self.ren.AddActor(lines)
        self.ren.RemoveAllLights()
        self.ren.AutomaticLightCreationOff()
        for pos, power in (((-0.6, 0.9, 1.0), 0.95), ((1.0, 0.1, 0.8), 0.5)):       # key and fill, fixed to camera
            light = vtk.vtkLight()
            light.SetLightTypeToCameraLight()
            light.SetPosition(*pos), light.SetIntensity(power)
            self.ren.AddLight(light)
        self.win = vtk.vtkRenderWindow()
        self.win.SetOffScreenRendering(1)
        self.win.SetAlphaBitPlanes(1)
        self.win.SetMultiSamples(0)
        self.win.SetSize(size[0] * 2, size[1] * 2)                                    # drawn at 2x, then scaled down
        self.win.AddRenderer(self.ren)
        self.cam = self.ren.GetActiveCamera()
        self.cam.ParallelProjectionOn()
        self.cam.SetParallelScale(span / 2)
        self.cam.SetViewUp(0, 0, 1)

    def frame(self, degrees: float) -> Image.Image:
        a, r = np.radians(degrees), 1000
        d = np.array([np.cos(a) * np.cos(self.elev), np.sin(a) * np.cos(self.elev), np.sin(self.elev)])
        self.cam.SetFocalPoint(*self.center)
        self.cam.SetPosition(*(self.center + r * d))
        self.ren.ResetCameraClippingRange()
        self.win.Render()
        grab = vtk.vtkWindowToImageFilter()
        grab.SetInput(self.win)
        grab.SetInputBufferTypeToRGBA()
        grab.ReadFrontBufferOff()
        grab.Update()
        out = grab.GetOutput()
        w, h, _ = out.GetDimensions()
        px = vnp.vtk_to_numpy(out.GetPointData().GetScalars()).reshape(h, w, 4)[::-1]
        return Image.fromarray(px.copy(), "RGBA").resize(self.size, Image.LANCZOS)


# ------------------------------------------------------------------ drawing helpers
class Pen:
    """ImageDraw in layout units: scales every coordinate by S."""

    def __init__(self, im: Image.Image):
        self.im, self.d = im, ImageDraw.Draw(im)

    def box(self, x0, y0, x1, y1, fill=PANEL, outline=LINE, width=1, r=8):
        self.d.rounded_rectangle([x0 * S, y0 * S, x1 * S, y1 * S], r * S, fill=fill, outline=outline, width=round(width * S))

    def text(self, x, y, s, f, fill=TEXT, anchor="la"):
        self.d.text((x * S, y * S), s, font=f, fill=fill, anchor=anchor)

    def paste(self, x, y, pic):
        self.im.paste(pic, (round(x * S), round(y * S)), pic)


def canvas(h: int) -> Image.Image:
    im = Image.new("RGB", (round(W * S), round(h * S)), BG)
    d = ImageDraw.Draw(im)
    for v in range(0, W, 22):
        d.line([(v * S, 0), (v * S, h * S)], fill=GRID)
        d.line([(0, v * S), (W * S, v * S)], fill=GRID)
    return im


def make_mark(state: str) -> Image.Image:
    """Round status mark (tick, cross or empty ring), drawn large and scaled down so it is smooth."""
    k = 8
    im = Image.new("RGBA", (18 * k, 18 * k))
    d = ImageDraw.Draw(im)
    if state == "wait":
        d.ellipse([k, k, 17 * k, 17 * k], outline=LINE, width=2 * k)
    else:
        d.ellipse([0, 0, 18 * k - 1, 18 * k - 1], fill=OK if state == "ok" else BAD)
        for line in ([(5, 9.5), (8, 12.5), (13, 6)],) if state == "ok" else ([(6, 6), (12, 12)], [(12, 6), (6, 12)]):
            d.line([(x * k, y * k) for x, y in line], fill=BG, width=2 * k, joint="curve")
    return im.resize((round(18 * S), round(18 * S)), Image.LANCZOS)


def save_gif(frames: list[Image.Image], path: Path, ms: int) -> None:
    pick = frames[:: max(1, len(frames) // 12)]
    sheet = Image.new("RGB", (frames[0].width, frames[0].height * len(pick)))
    for i, f in enumerate(pick):
        sheet.paste(f, (0, i * f.height))
    pal = sheet.quantize(128, method=Image.Quantize.MEDIANCUT)
    out = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
    out[0].save(path, save_all=True, append_images=out[1:], duration=ms, loop=0, optimize=True, disposal=1)
    print(f"{path.name}: {len(frames)} frames, {path.stat().st_size / 1e6:.1f} MB")


# ------------------------------------------------------------------ demo.gif
SPEC = "Wheel spacer: disc 150 mm diameter, 20 mm thick, center bore 65 mm diameter, 5 bolt holes each 15 mm diameter."
CHECKS = ["one valid, closed solid", "rebuilds at 21 mm thickness", "overall size 150 × 150 × 20 mm",
          "holes: 5 × Ø15, 1 × Ø65", "every hole is complete", "walls at least 3 mm", "thickness 20 mm"]
FAILS = 4                                                        # index in CHECKS of what attempt 1 failed
OLD = "- bolt_radius = outer_d / 2 - min_ligament"               # the line the repair changed (attempt_01 → 02)
NEW = "+ bolt_radius = outer_d / 2 - min_ligament - bolt_d / 2"


def build_attempt(n: int, tmp: Path) -> Path:
    """Attempts store code only; run it again in the project's sandbox to get the mesh."""
    out = tmp / f"a{n}"
    out.mkdir()
    subprocess.run([sys.executable, "-m", "cadagent.geometry.runner", str(DEMO_RUN / f"attempt_{n:02d}/code.py"),
                    str(out)], check=True, capture_output=True)
    return out / "model.stl"


def bolt_hole_faces(mesh: trimesh.Trimesh) -> np.ndarray:
    """Faces of the five bolt holes of attempt 1 (Ø15 on a Ø144 circle)."""
    a = np.radians(72 * np.arange(5))
    centers = 72 * np.c_[np.cos(a), np.sin(a)]
    c = mesh.triangles_center[:, :2]
    near = np.abs(np.linalg.norm(c[:, None] - centers[None], axis=2) - 7.5).min(1) < 0.3
    return near & (np.abs(mesh.face_normals[:, 2]) < 0.1)


def demo() -> None:
    h, view, fps = 470, (430, 300), 12.5
    f_spec, f_head, f_row, f_msg, f_code = font(16), font(17, bold=True), font(15), font(16, bold=True), font(15, mono=True)
    with tempfile.TemporaryDirectory() as t:
        one, two = build_attempt(1, Path(t)), build_attempt(2, Path(t))
        parts = {"1": Turntable(one, view, 134), "1red": Turntable(one, view, 134, red_faces=bolt_hole_faces),
                 "2": Turntable(two, view, 134)}
    marks = {s: make_mark(s) for s in ("wait", "ok", "bad")}
    # seconds at which things happen
    typed, a1, tick, fail_msg, diff1, diff2, a2, done, end = 1.4, 2.4, 0.26, 4.9, 6.4, 7.2, 9.4, 11.7, 14.8
    base, frames = canvas(h), []
    for i in range(int(end * fps)):
        s = i / fps
        im = base.copy()
        d = Pen(im)
        # the spec, typed
        d.box(14, 14, W - 14, 58)
        d.text(28, 25, SPEC if s >= typed else SPEC[: int(len(SPEC) * (s + 0.4) / (typed + 0.4))], f_spec)
        second = s >= a2
        start = a2 if second else a1
        if s < a1:
            d.text(W / 2, 225, "A local LLM reads the spec and writes CadQuery code", f_head, anchor="mm")
            d.text(W / 2, 255, "Python builds the part and measures it", f_row, MUTED, anchor="mm")
        else:
            # the part and its checks
            seen = max(0, min(len(CHECKS), int((s - start - 0.5) / tick)))
            pic = parts["2" if second else "1red" if seen > FAILS else "1"].frame(20 + 360 * i / (end * fps))
            fade = min(1.0, (s - start) / 0.35 + 0.15)
            pic.putalpha(pic.getchannel("A").point(lambda v: int(v * fade)))
            d.paste(14, 72, pic)
            d.text(500, 78, f"Attempt {2 if second else 1}", f_head)
            if seen == len(CHECKS):
                d.text(W - 24, 79, "7 of 7 passed" if second else "6 of 7 passed", f_msg, OK if second else BAD, "ra")
            for k, name in enumerate(CHECKS):
                state = "wait" if k >= seen else "bad" if k == FAILS and not second else "ok"
                d.paste(502, 114 + k * 35, marks[state])
                d.text(532, 112 + k * 35, name, f_row, {"wait": MUTED, "ok": TEXT, "bad": BAD}[state])
        # what happens next
        if fail_msg <= s < a2 or s >= done:
            d.box(14, 380, W - 14, h - 14)
        if fail_msg <= s < diff1:
            d.text(28, 389, "Measured: 5 holes break out of the edge", f_msg, BAD)
            d.text(28, 418, "The measurement goes back to the model, which repairs its own script.", f_row, MUTED)
        elif diff1 <= s < a2:
            d.text(28, 390, OLD, f_code, BAD)
            if s >= diff2:
                d.text(28, 419, NEW[: int((s - diff2) * 60) + 1], f_code, OK)
        elif s >= done:
            d.text(28, 389, "All checks passed", f_msg, OK)
            d.text(28, 418, "Exported as model.step, model.stl and a parametric CadQuery script.", f_row, MUTED)
        frames.append(im)
    save_gif(frames, DOCS / "demo.gif", 80)


# ------------------------------------------------------------------ results.gif
ROWS = [("wheel_spacer", "Wheel spacer", 205), ("sensor_bracket", "Sensor bracket", 108), ("bracket", "L bracket", 112)]
# Passed every automatic check, but looking at the part shows a gap in the checks (explained in the README).
GAPS = {("wheel_spacer", 3), ("sensor_bracket", 0), ("sensor_bracket", 4)}


def results() -> None:
    rows = {(r["spec"], int(r["seed"])): r for r in csv.DictReader(open(ROOT / "results/results.csv", encoding="utf-8"))}
    cw, ch, x0, y0, gap, n = 138, 124, 152, 14, 6, 60
    h = y0 + 3 * (ch + gap) + 36
    f_name, f_num, f_small = font(16, bold=True), font(26, bold=True), font(12)
    base = canvas(h)
    d = Pen(base)
    cells = []
    for i, (spec, title, span) in enumerate(ROWS):
        y = y0 + i * (ch + gap)
        runs = [rows[(spec, s)] for s in range(5)]
        d.text(16, y + 26, title, f_name)
        d.text(16, y + 48, f"{sum(r['success'] == 'True' for r in runs)} / 5", f_num)
        for s, r in enumerate(runs):
            x = x0 + s * (cw + gap)
            col = BAD if r["success"] != "True" else WARN if (spec, s) in GAPS else OK
            d.box(x, y, x + cw, y + ch, outline=col, width=1.6)
            tries = int(r["attempts"])
            d.text(x + cw / 2, y + ch - 13, f"{tries} attempt{'s' * (tries > 1)}", f_small, MUTED, "mm")
            cells.append((x + 3, y + 3, Turntable(ROOT / r["run_dir"] / "model.stl", (cw - 6, ch - 26), span * 0.8)))
    x = x0
    for col, label in ((OK, "passed every check"), (WARN, "passed, but the checks missed something"), (BAD, "did not pass")):
        d.box(x, h - 26, x + 12, h - 14, fill=col, outline=None, r=3)
        d.text(x + 19, h - 20, label, f_small, anchor="lm")
        x += 44 + f_small.getlength(label) / S
    frames = []
    for i in range(n):
        im = base.copy()
        for x, y, part in cells:
            Pen(im).paste(x, y, part.frame(25 + 360 * i / n))
        frames.append(im)
    save_gif(frames, DOCS / "results.gif", 100)


if __name__ == "__main__":
    demo()
    results()
