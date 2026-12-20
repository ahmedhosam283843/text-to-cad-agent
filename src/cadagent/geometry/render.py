"""PNG of an STL: four orthographic views (iso, front, side, top), shaded, with the part's edges outlined.

A small z-buffer draws only the surfaces the camera sees, so there are no sorting artefacts and no triangle
lines. Faces that meet at less than 20 degrees form one surface; an edge is drawn where the visible surface
changes (a sharp edge, an outline, or one surface seen behind another)."""
from __future__ import annotations

import os
from pathlib import Path

# Draw off-screen. Set before matplotlib is imported: a notebook (Colab) passes its own backend to child processes
# in MPLBACKEND, which does not exist outside the notebook and makes the import itself fail.
os.environ["MPLBACKEND"] = "Agg"
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import trimesh  # noqa: E402

PX = 480                                       # pixels per view
VIEWS = {"iso": ((1, -1, 1), (0, 0, 1)), "front (from -Y)": ((0, -1, 0), (0, 0, 1)),
         "side (from +X)": ((1, 0, 0), (0, 0, 1)), "top (from +Z)": ((0, 0, 1), (0, 1, 0))}


def _view(mesh: trimesh.Trimesh, eye, up, surface: np.ndarray) -> np.ndarray:
    """One orthographic view as an image: depth-buffered, shaded, with edges where the visible surface changes."""
    w = np.asarray(eye, float) / np.linalg.norm(eye)
    u = np.cross(up, w); u /= np.linalg.norm(u)
    v = np.cross(w, u)
    p = (mesh.vertices - mesh.bounds.mean(0)) @ np.c_[u, v, w]          # screen x, y; z towards the camera
    s = (PX / 2 - 10) / np.linalg.norm(mesh.extents / 2)                   # same scale in every view
    xy = np.c_[PX / 2 + p[:, 0] * s, PX / 2 - p[:, 1] * s][mesh.faces]     # (faces, 3, 2) in pixels
    z = p[:, 2][mesh.faces]
    depth, face = np.full((PX, PX), -np.inf), np.full((PX, PX), -1)
    for f in np.flatnonzero(mesh.face_normals @ w > 1e-9):               # back faces are never visible
        a, b, c = xy[f]
        det = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1])
        if abs(det) < 1e-9:
            continue
        x0, y0 = np.clip(np.floor(xy[f].min(0)).astype(int), 0, PX - 1)
        x1, y1 = np.clip(np.ceil(xy[f].max(0)).astype(int), 0, PX - 1)
        X, Y = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        l1 = ((X - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (Y - a[1])) / det
        l2 = ((b[0] - a[0]) * (Y - a[1]) - (X - a[0]) * (b[1] - a[1])) / det
        zz = (1 - l1 - l2) * z[f, 0] + l1 * z[f, 1] + l2 * z[f, 2]
        win = depth[y0:y1 + 1, x0:x1 + 1]
        hit = (l1 >= -1e-6) & (l2 >= -1e-6) & (l1 + l2 <= 1 + 1e-6) & (zz > win)
        win[hit] = zz[hit]
        face[y0:y1 + 1, x0:x1 + 1][hit] = f
    light = 0.3 * u + 0.4 * v + w
    shade = 0.45 + 0.55 * np.clip(mesh.face_normals @ (light / np.linalg.norm(light)), 0, 1)
    img = np.where(face[..., None] >= 0, shade[face][..., None] * [0.45, 0.62, 0.85], 1.0)
    label = np.where(face >= 0, surface[face], -1)
    edge = np.zeros((PX, PX), bool)
    edge[:, 1:] |= label[:, 1:] != label[:, :-1]
    edge[1:, :] |= label[1:, :] != label[:-1, :]
    img[edge] = 0.15
    return img


def _load(stl_path: str | Path) -> tuple[trimesh.Trimesh, np.ndarray]:
    mesh = trimesh.load_mesh(str(stl_path))
    smooth = mesh.face_adjacency[mesh.face_adjacency_angles < np.radians(20)]
    return mesh, trimesh.graph.connected_component_labels(smooth, node_count=len(mesh.faces))


def render_iso(stl_path: str | Path, png_path: str | Path) -> None:
    """Only the iso view, without title or labels (for the vision critic: one picture, nothing to read)."""
    mesh, surface = _load(stl_path)
    plt.imsave(png_path, _view(mesh, *VIEWS["iso"], surface))


def render_stl(stl_path: str | Path, png_path: str | Path, title: str = "") -> None:
    """Draw iso, front, side and top views of an STL into one PNG with a title."""
    mesh, surface = _load(stl_path)
    fig, axes = plt.subplots(2, 2, figsize=(8, 8.4), dpi=110)
    for ax, (name, (eye, up)) in zip(axes.flat, VIEWS.items()):
        ax.imshow(_view(mesh, eye, up, surface))
        ax.set_title(name, fontsize=9)
        ax.set_axis_off()
    x, y, z = mesh.extents
    fig.suptitle(f"{title}\nsize {x:.1f} x {y:.1f} x {z:.1f} mm (X x Y x Z)".strip(), fontsize=10)
    fig.tight_layout()
    fig.savefig(png_path)
    plt.close(fig)
