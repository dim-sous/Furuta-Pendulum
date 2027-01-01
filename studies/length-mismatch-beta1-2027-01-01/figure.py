"""The figure of this study, in the form of on-and-off.png of the study length-mismatch-2026-12-31: for each simulated
plant, three numbers of the closed-loop simulations with the weight of the terminal cost 1, with "Estimate length
factor" on and off. Every repeat is drawn as its own filled mark. A ring is the first repeat made again with the
integration step of the simulated plant and of the EKF halved (the numbers that halved.py wrote): it lies around the
filled marks where halving the step moves nothing. All 42 closed-loop simulations run their 8 s.
Usage: uv run --no-sync python <this file> <the json of compare.py> <the json of halved.py> <the png to write>"""
import json
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.legend_handler import HandlerTuple
from matplotlib.lines import Line2D

BLUE, ORANGE, TEXT, SECONDARY, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6"
PLANTS = {"none": "no model parameter off", "motor0.7": "motor torque × 0.7", "motor1.3": "motor torque × 1.3",
          "mass0.7": "mass of the pendulum × 0.7", "mass1.3": "mass of the pendulum × 1.3",
          "friction0.7": "friction × 0.7", "friction1.3": "friction × 1.3"}
PANELS = [("for_good", "time from which the angle of\nthe pendulum θ₂ stays within 2° of\nthe unstable equilibrium [s]", (0, 2.2)),
          ("tap_swing", "largest angle of the pendulum θ₂\nfrom the unstable equilibrium\nafter the disturbance [deg]", (0, 5.2)),
          ("arm_swing", "furthest angle of the arm θ₁\nfrom its start [deg]", (0, 400))]
DURATION = 8.0                                                                     # s, of every closed-loop simulation here
SETS = [("beta = 1, estimate on", BLUE, "o",
         "the NMPC predicts with the EKF's estimate of the length factor (\"Estimate length factor\" on)"),
        ("beta = 1, estimate off", ORANGE, "D", "the NMPC predicts with the nominal length (\"Estimate length factor\" off)")]

table, halved = json.load(open(sys.argv[1])), json.load(open(sys.argv[2]))
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "text.color": TEXT, "axes.labelcolor": TEXT,
                     "xtick.color": SECONDARY, "ytick.color": TEXT, "axes.edgecolor": GRID})
fig, axes = plt.subplots(1, 3, figsize=(12.5, 5.0), sharey=True)
rows = list(PLANTS)
for ax, (key, label, limits) in zip(axes, PANELS):
    for which, colour, marker, name in SETS:
        offset = -0.16 if which.endswith("on") else 0.16
        assert all(ended >= DURATION - 1e-9 for plant in rows for ended in table[plant]["ended"][which])
        marks = [(value, rows.index(plant) + offset) for plant in rows for value in table[plant][key][which]]
        assert all(value is not None for value, _ in marks), key
        ax.scatter([m[0] for m in marks], [m[1] for m in marks], s=62, color=colour, marker=marker, edgecolors="white",
                   linewidths=1.2, zorder=3, label=name)
        short = "on" if which.endswith("on") else "off"
        assert all(halved[f"{short}, {plant}"]["8"]["ended"] >= DURATION - 1e-9 for plant in rows)
        ax.scatter([halved[f"{short}, {plant}"]["8"][key] for plant in rows], [rows.index(plant) + offset for plant in rows],
                   s=150, facecolors="none", edgecolors=colour, marker=marker, linewidths=1.3, zorder=4)
    if key == "arm_swing":
        ax.axvline(360, color=SECONDARY, linewidth=1.5, linestyle=(0, (4, 3)), zorder=1, label="one whole turn of the arm, 360°")
    ax.set_xlim(*limits)
    ax.set_xlabel(label)
    ax.grid(axis="x", color=GRID, linewidth=0.8, zorder=0)
    ax.set_axisbelow(True)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.tick_params(axis="y", length=0)
    for row in range(len(rows) - 1):
        ax.axhline(row + 0.5, color=GRID, linewidth=0.6, zorder=0)
axes[0].set_yticks(range(len(rows)), [PLANTS[plant] for plant in rows])
axes[0].set_ylim(len(rows) - 0.5, -0.5)
handles, labels = axes[2].get_legend_handles_labels()
rings = tuple(Line2D([], [], linestyle="none", marker=marker, markersize=10, markerfacecolor="none", markeredgecolor=colour,
                     markeredgewidth=1.3) for _, colour, marker, _ in SETS)
handles.insert(2, rings)
labels.insert(2, "ring: the first of the three again, with the integration step of the simulated plant and of the EKF halved")
fig.legend(handles, labels, loc="upper left", bbox_to_anchor=(0.01, 1.0), frameon=False, ncol=1, fontsize=10,
           handletextpad=0.6, borderaxespad=0.2, handler_map={tuple: HandlerTuple(ndivide=None, pad=0.6)}, handlelength=2.6)
fig.tight_layout(rect=(0, 0, 1, 0.80))
fig.savefig(sys.argv[3], dpi=170)
