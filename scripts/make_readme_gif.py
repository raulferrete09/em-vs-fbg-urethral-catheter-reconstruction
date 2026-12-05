"""Render the rotating pointwise-error preview used at the top of README.md.

Uses the same exported case and colour scale as the viewer's default view.
Usage: python scripts/make_readme_gif.py [case_json] [output_gif]
"""

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.animation import FuncAnimation, PillowWriter
from mpl_toolkits.mplot3d.art3d import Line3DCollection

ROOT = Path(__file__).resolve().parents[1]
case_path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "public/data/C4/7-em/acquisition_02.json"
output = Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / ".github/preview.gif"

case = json.loads(case_path.read_text(encoding="utf-8"))
geometry = {key: np.asarray(value) for key, value in case["geometry"].items()}
cap = case["display"]["shared_phantom_color_cap_mm"]
pred, error = geometry["prediction_mm"], geometry["prediction_error_mm"]

background = "#f5f6f7"
fig = plt.figure(figsize=(6.4, 4.0), dpi=100, facecolor=background)
ax = fig.add_axes([0, -0.05, 0.86, 1.1], projection="3d", facecolor=background)
ax.set_axis_off()

ax.plot(*geometry["complete_gt_mm"].T, color="#bfc4c8", linewidth=0.9)
ax.plot(*geometry["matched_gt_mm"].T, color="#30363b", linewidth=1.2)
segments = np.stack([pred[:-1], pred[1:]], axis=1)
colors = plt.cm.viridis(np.clip((error[:-1] + error[1:]) / 2 / cap, 0, 1))
ax.add_collection3d(Line3DCollection(segments, colors=colors, linewidths=3.2))
ax.scatter(*geometry["sensors_mm"].T, s=26, c="white", edgecolors="#20262b", linewidths=1.2, depthshade=False)

points = np.vstack([geometry["complete_gt_mm"], pred])
center = (points.max(axis=0) + points.min(axis=0)) / 2
half = (points.max(axis=0) - points.min(axis=0)).max() / 2
for set_lim, c in zip((ax.set_xlim, ax.set_ylim, ax.set_zlim), center):
    set_lim(c - half, c + half)
ax.set_box_aspect((1, 1, 1), zoom=1.9)

colorbar_ax = fig.add_axes([0.87, 0.2, 0.025, 0.6])
colorbar = fig.colorbar(plt.cm.ScalarMappable(norm=plt.Normalize(0, cap), cmap="viridis"), cax=colorbar_ax)
colorbar.set_label("Pointwise error (mm)", fontsize=8, color="#4a555c")
colorbar.ax.tick_params(labelsize=7, colors="#4a555c")
colorbar.outline.set_visible(False)
fig.text(0.03, 0.93, f"{case['phantom']} · {case['system']} · acquisition {case['acquisition']}",
         fontsize=9, fontweight="bold", color="#20262b")

frames = 72
animation = FuncAnimation(fig, lambda i: ax.view_init(elev=22, azim=-45 + 360 * i / frames), frames=frames)
output.parent.mkdir(parents=True, exist_ok=True)
animation.save(output, writer=PillowWriter(fps=18))
print(f"Wrote {output} ({output.stat().st_size / 1e6:.2f} MB)")
