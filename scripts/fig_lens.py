"""Converging-lens ray diagram for the Physics for Life Sciences teaching card.

Writes scripts/sources/life-sci-lens.png; thumbs.py turns it into the card image.
Run: python3 scripts/fig_lens.py && python3 scripts/thumbs.py life-sci
"""

from pathlib import Path

import matplotlib.pyplot as plt
import scienceplots  # noqa: F401  (registers the 'science' style)
from matplotlib.patches import Ellipse

OUT = Path(__file__).resolve().parent / "sources" / "life-sci-lens.png"

F = 1.0  # focal length
U, H = -2.5, 0.8  # object position and height
V = 1 / (1 / F + 1 / U)  # thin-lens image position
HI = H * V / U  # image height (negative: inverted)

RAY = "#b2182b"
IMAGE = "#2166ac"
LW = 3.6
Y_MIN = -1.3  # bottom of the frame; ray 1 stops here instead of being clipped

plt.style.use(["science", "no-latex"])
fig, ax = plt.subplots(figsize=(6.4, 3.0))

ax.axhline(0, color="0.55", lw=1.5, zorder=0)
ax.add_patch(
    Ellipse((0, 0), 0.22, 2.4, facecolor="#cfe8f3", edgecolor="#4a90b8", lw=2, zorder=1)
)

# focal points; the far label sits above the axis so the central ray doesn't cross it
for x, dy, va in ((-F, -0.17, "top"), (F, 0.15, "bottom")):
    ax.plot(x, 0, "o", color="0.2", ms=10, zorder=3)
    ax.text(x, dy, "F", ha="center", va=va, fontsize=22, color="0.2")

x_end = 2.9
x1_end = F * (H - Y_MIN) / H  # where ray 1 reaches the bottom of the frame
# 1. parallel to the axis, then through the far focal point
ax.plot([U, 0, x1_end], [H, H, Y_MIN], color=RAY, lw=LW, zorder=2)
# 2. straight through the centre of the lens
ax.plot([U, x_end], [H, H * x_end / U], color=RAY, lw=LW, zorder=2)
# 3. through the near focal point, then parallel to the axis
ax.plot([U, 0, x_end], [H, HI, HI], color=RAY, lw=LW, zorder=2)

arrow = dict(
    width=0.08, head_width=0.26, head_length=0.18, length_includes_head=True, zorder=5
)
ax.arrow(U, 0, 0, H, color="0.1", **arrow)
ax.arrow(V, 0, 0, HI, color=IMAGE, **arrow)

ax.set_xlim(-3.0, x_end)
ax.set_ylim(Y_MIN, -Y_MIN)
ax.set_aspect("equal")
ax.axis("off")

OUT.parent.mkdir(exist_ok=True)
fig.savefig(OUT, dpi=300, bbox_inches="tight", pad_inches=0.02, facecolor="white")
print(f"wrote {OUT}")
