"""The figure of this study: for each length of the pendulum of the simulated plant (0.7, 1 and 1.3 times the system
model's), three numbers of the closed-loop simulations with the weight of the terminal cost 1, with "Estimate length
factor" on and off. Every repeat is drawn as its own filled mark, the three of a condition one above the other. A
ring is the first repeat made again with the integration step of the simulated plant and of the EKF halved (the
numbers that halved.py wrote; the right length has none here). A condition whose records end before the number exists
has a line of text in its place, which says when they end.
Usage: uv run --no-sync python <this file> <the json of gain.py> <the json of halved.py> <the png to write>"""
import json
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.legend_handler import HandlerTuple
from matplotlib.lines import Line2D

BLUE, ORANGE, TEXT, SECONDARY, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6"
ROWS = {"0.7": "pendulum 30 % shorter\nthan in the system model", "1.0": "length as in\nthe system model",
        "1.3": "pendulum 30 % longer\nthan in the system model"}
SPREAD = (-0.075, 0.0, 0.075)                       # the three repeats of a condition, one above the other

table, halved = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
early = {row: table[row]["covered"] for row in ROWS if table[row]["covered"] < 1}
assert list(early) == ["1.3"], early                # the label of the third panel names this row
PANELS = [("for_good", "time from which the angle of\nthe pendulum θ₂ stays within 2° of\nthe unstable equilibrium [s]", (0, 1.7)),
          ("tap_swing", "largest angle of the pendulum θ₂\nfrom the unstable equilibrium\nafter the disturbance [deg]", (0, 4.6)),
          ("speed_rms_common", "RMS estimation error of the angular velocity\nof the pendulum θ̇₂ over the first second [deg/s]\n"
                               f"(30 % longer: over the first {early['1.3']:.3f} s)", (0, 32))]
SETS = [("estimate on", "on", BLUE, "o",
         "the NMPC predicts with the EKF's estimate of the length factor (\"Estimate length factor\" on)"),
        ("estimate off", "off", ORANGE, "D", "the NMPC predicts with the nominal length (\"Estimate length factor\" off)")]

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "text.color": TEXT, "axes.labelcolor": TEXT,
                     "xtick.color": SECONDARY, "ytick.color": TEXT, "axes.edgecolor": GRID})
fig, axes = plt.subplots(1, 3, figsize=(12.5, 4.1), sharey=True)
rows = list(ROWS)
for ax, (key, label, limits) in zip(axes, PANELS):
    for which, short, colour, marker, name in SETS:
        offset = -0.17 if short == "on" else 0.17
        marks = [(value, rows.index(row) + offset + SPREAD[repeat]) for row in rows
                 for repeat, value in enumerate(table[row][key][which]) if value is not None]
        ax.scatter([m[0] for m in marks], [m[1] for m in marks], s=62, color=colour, marker=marker, edgecolors="white",
                   linewidths=1.2, zorder=3, label=name)
        rings = [(halved[f"{short}, {row}"]["8"].get(key), rows.index(row) + offset + SPREAD[0]) for row in rows
                 if f"{short}, {row}" in halved]
        rings = [ring for ring in rings if ring[0] is not None]
        ax.scatter([r[0] for r in rings], [r[1] for r in rings], s=150, facecolors="none", edgecolors=colour, marker=marker,
                   linewidths=1.3, zorder=4)
        for row in rows:                                   # no number: say when the records of the condition end
            ended = table[row]["ended"][which]
            if all(value is None for value in table[row][key][which]):
                assert max(ended) - min(ended) < 1e-9
                ax.text(0.03, rows.index(row) + offset, f"the three simulations end at {ended[0]:.3f} s",
                        transform=ax.get_yaxis_transform(), va="center", ha="left", fontsize=9, color=SECONDARY)
    ax.set_xlim(*limits)
    ax.set_xlabel(label)
    ax.grid(axis="x", color=GRID, linewidth=0.8, zorder=0)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.tick_params(axis="y", length=0)
    for row in range(len(rows) - 1):
        ax.axhline(row + 0.5, color=GRID, linewidth=0.6, zorder=0)
axes[0].set_yticks(range(len(rows)), [ROWS[row] for row in rows])
axes[0].set_ylim(len(rows) - 0.5, -0.5)
handles, labels = axes[0].get_legend_handles_labels()
rings = tuple(Line2D([], [], linestyle="none", marker=marker, markersize=10, markerfacecolor="none", markeredgecolor=colour,
                     markeredgewidth=1.3) for _, _, colour, marker, _ in SETS)
handles.append(rings)
labels.append("ring: the first of the three again, with the integration step of the simulated plant and of the EKF halved")
fig.legend(handles, labels, loc="upper left", bbox_to_anchor=(0.01, 1.0), frameon=False, ncol=1, fontsize=10,
           handletextpad=0.6, borderaxespad=0.2, handler_map={tuple: HandlerTuple(ndivide=None, pad=0.6)}, handlelength=2.6)
fig.tight_layout(rect=(0, 0, 1, 0.80))
fig.savefig(sys.argv[3], dpi=170)
