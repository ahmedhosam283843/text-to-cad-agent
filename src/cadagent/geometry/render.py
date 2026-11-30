"""Quick PNG render of an STL (isometric + top view) with matplotlib, no GUI needed."""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import trimesh  # noqa: E402
from mpl_toolkits.mplot3d.art3d import Poly3DCollection  # noqa: E402


def render_stl(stl_path: str | Path, png_path: str | Path, title: str = "") -> None:
    mesh = trimesh.load_mesh(str(stl_path))
    tris = mesh.vertices[mesh.faces]
    light = np.array([0.4, -0.5, 0.75])
    light /= np.linalg.norm(light)
    shade = 0.35 + 0.65 * np.clip(mesh.face_normals @ light, 0, 1)
    colors = np.c_[0.30 * shade, 0.50 * shade, 0.80 * shade, np.ones_like(shade)]
    lo, hi = mesh.bounds
    c, span = (lo + hi) / 2, (hi - lo).max() / 2

    fig = plt.figure(figsize=(8, 4), dpi=110)
    for i, (elev, azim, name) in enumerate([(25, -60, "iso"), (90, -90, "top")]):
        ax = fig.add_subplot(1, 2, i + 1, projection="3d")
        ax.add_collection3d(Poly3DCollection(tris, facecolors=colors, edgecolor=colors, linewidth=0.2))
        for setter, k in ((ax.set_xlim, 0), (ax.set_ylim, 1), (ax.set_zlim, 2)):
            setter(c[k] - span, c[k] + span)
        ax.set_box_aspect((1, 1, 1))
        ax.view_init(elev=elev, azim=azim)
        ax.set_title(name, fontsize=9)
        ax.set_axis_off()
    if title:
        fig.suptitle(title, fontsize=10)
    fig.tight_layout()
    fig.savefig(png_path)
    plt.close(fig)
