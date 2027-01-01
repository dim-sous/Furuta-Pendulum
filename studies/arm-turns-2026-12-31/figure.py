"""The figure of this study: for each condition, the arm's furthest angle from its start and the time at which the
pendulum is first within 2 deg of the unstable equilibrium, every repeat drawn as its own mark.
Usage: uv run --no-sync python <this file> <the json that table.py wrote> <the png to write>"""
import json
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BLUE, TEXT, SECONDARY, GRID = "#257de0", "#191919", "#666666", "#e6e6e6"
PANELS = [("arm_swing", "furthest angle of the arm θ₁ from its start [deg]", True),
          ("first", "time at which the angle of the pendulum θ₂ is first\nwithin 2° of the unstable equilibrium [s]", False)]

table = json.load(open(sys.argv[1]))
rows, gap = list(table), 0.6                                           # the steps, a gap, then the three other conditions
steps = sum(row["arm"] == row["pend"] and row["nmpc"] == row["ekf"] == 1.0 for row in table.values())
joints = sum(row["nmpc"] == row["ekf"] == 1.0 for row in table.values())           # then one joint alone, then the models
ys = [i + gap * ((i >= steps) + (i >= joints)) for i in range(len(rows))]
labels = [label.replace("both joints times", "both joints ×").replace("arm alone times", "the arm alone ×")
          .replace("pendulum alone times", "the pendulum alone ×")
          .replace(", and the system model of", ", and × 1.3 as well in\nthe system model of").replace(" too", "") for label in rows]
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "text.color": TEXT, "axes.labelcolor": TEXT,
                     "xtick.color": SECONDARY, "ytick.color": TEXT, "axes.edgecolor": GRID})
fig, axes = plt.subplots(1, 2, figsize=(11.5, 7.0), sharey=True)
for ax, (key, label, log) in zip(axes, PANELS):
    marks = [(value, y) for row, y in zip(rows, ys) for value in table[row][key] if value is not None]
    ax.scatter([m[0] for m in marks], [m[1] for m in marks], s=62, color=BLUE, edgecolors="white", linewidths=1.2, zorder=3)
    for row, y in zip(rows, ys):
        if not any(value is not None for value in table[row][key]):
            ax.text(0.5, y, "never within 2°, in 8 s", transform=ax.get_yaxis_transform(), ha="center", va="center",
                    color=SECONDARY, fontsize=9)
    if log:
        ax.set_xscale("log")
        ax.set_xticks([50, 100, 200, 500, 1000, 2000, 5000, 10000], ["50", "100", "200", "500", "1000", "2000", "5000", "10000"])
        ax.minorticks_off()
        ax.axvline(360, color=SECONDARY, linewidth=1.5, linestyle=(0, (4, 3)), zorder=1, label="one whole turn of the arm, 360°")
    ax.set_xlabel(label)
    ax.grid(axis="x", color=GRID, linewidth=0.8, zorder=0)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.tick_params(axis="y", length=0)
axes[0].set_yticks(ys, labels)
axes[0].text(-0.02, 1.02, "friction of the simulated plant,\nas a multiple of its default:",
             transform=axes[0].transAxes, ha="right", va="bottom", fontsize=10)
axes[0].set_ylim(ys[-1] + 0.6, -0.6)
handles, names = axes[0].get_legend_handles_labels()
axes[0].legend(handles, names, loc="lower right", bbox_to_anchor=(1.0, 1.01), frameon=False, fontsize=10, borderaxespad=0.0)
fig.tight_layout()
fig.savefig(sys.argv[2], dpi=170)
