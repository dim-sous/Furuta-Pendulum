"""The figure of this study: one row for each friction of the simulated plant and each pair of the NMPC's settings,
with the arm's furthest angle from its start and the time at which the pendulum is first within 2 deg of the unstable
equilibrium, every repeat drawn as its own mark. A row whose records end before 8 s has no mark: a line of text says
when they end.
Usage: uv run --no-sync python <this file> <the json that table.py wrote> <the png to write>"""
import json
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.transforms import blended_transform_factory

TEXT, SECONDARY, GRID = "#191919", "#666666", "#e6e6e6"
SERIES = {"terminal weight 0, horizon 0.5 s": ("#257de0", "o", "terminal weight 0, prediction horizon 0.5 s"),
          "terminal weight 1, horizon 0.5 s": ("#f47230", "D", "terminal weight 1, prediction horizon 0.5 s"),
          "terminal weight 0, horizon 1 s": ("#00b894", "s", "terminal weight 0, prediction horizon 1 s")}
PANELS = [("arm_swing", "furthest angle of the arm θ₁ from its start [deg]", True, 420),
          ("first", "time at which the angle of the pendulum θ₂ is first\nwithin 2° of the unstable equilibrium [s]", False,
           0.06)]

table = json.load(open(sys.argv[1]))
factors = sorted({row["factor"] for row in table.values()})
slot = {name: j for j, name in enumerate(SERIES)}
at = lambda row: factors.index(row["factor"]) * 3.7 + slot[row["set"]]                                    # noqa: E731
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "text.color": TEXT, "axes.labelcolor": TEXT,
                     "xtick.color": SECONDARY, "ytick.color": TEXT, "axes.edgecolor": GRID})
fig, axes = plt.subplots(1, 2, figsize=(13.6, 6.2), sharey=True)
for ax, (key, label, log, note_at) in zip(axes, PANELS):
    for name, (colour, marker, legend) in SERIES.items():
        rows = [row for row in table.values() if row["set"] == name and row["n"]]
        whole = [row for row in rows if min(row["ended"]) >= 8 - 1e-9]
        marks = [(value, at(row)) for row in whole for value in row[key] if value is not None]
        ax.scatter([m[0] for m in marks], [m[1] for m in marks], s=58, color=colour, marker=marker, edgecolors="white",
                   linewidths=1.2, zorder=3, label=legend)
        for row in rows:
            note = (f"the simulation ends at {max(row['ended']):.3f} s" if row not in whole else
                    "never within 2°, in 8 s" if not any(value is not None for value in row[key]) else None)
            if note:
                ax.text(note_at, at(row), note, ha="left", va="center", color=SECONDARY, fontsize=9)
    if log:
        ax.set_xscale("log")
        ax.set_xlim(40, 12000)
        ax.set_xticks([50, 100, 200, 500, 1000, 2000, 5000, 10000],
                      ["50", "100", "200", "500", "1000", "2000", "5000", "10000"])
        ax.minorticks_off()
        ax.axvline(360, color=SECONDARY, linewidth=1.5, linestyle=(0, (4, 3)), zorder=1,
                   label="one whole turn of the arm, 360°")
    else:
        ax.set_xlim(0, 3.2)
    ax.set_xlabel(label)
    ax.grid(axis="x", color=GRID, linewidth=0.8, zorder=0)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.tick_params(axis="y", length=0)
rows = [row for row in table.values() if row["n"]]
axes[0].set_yticks([at(row) for row in rows], [row["set"].replace("horizon", "prediction horizon") for row in rows])
axes[0].set_ylim(max(at(row) for row in rows) + 0.7, -0.7)
margin = blended_transform_factory(fig.transFigure, axes[0].transData)
for factor in factors:
    axes[0].text(0.014, factors.index(factor) * 3.7 + 1, f"× {factor}", transform=margin, ha="left", va="center",
                 fontsize=11)
fig.text(0.014, 0.975, "friction of both joints of the simulated plant,\nas a multiple of its default:", ha="left",
         va="top", fontsize=10)
handles, names = axes[0].get_legend_handles_labels()
fig.legend(handles, names, loc="upper center", ncol=2, frameon=False, fontsize=10, bbox_to_anchor=(0.66, 1.0))
fig.subplots_adjust(left=0.315, right=0.985, top=0.88, bottom=0.13, wspace=0.12)
fig.savefig(sys.argv[2], dpi=170)
