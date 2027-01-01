"""The figure of the comparison: for each simulated plant, three numbers of the closed-loop simulations with "Estimate
length factor" on (make.py) and off (make_off.py), every repeat drawn as its own mark. A closed-loop simulation that
ended before its 8 s is drawn hollow; a number that a set of records does not have is written as "never".
Usage: uv run --no-sync python <this file> <the json that compare.py wrote> <the png to write>"""
import json
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BLUE, ORANGE, TEXT, SECONDARY, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6"
PLANTS = {"none": "no model parameter off", "motor0.7": "motor torque × 0.7", "motor1.3": "motor torque × 1.3",
          "mass0.7": "mass of the pendulum × 0.7", "mass1.3": "mass of the pendulum × 1.3",
          "friction0.7": "friction × 0.7", "friction1.3": "friction × 1.3"}
PANELS = [("upright_for_good", "time from which the angle of\nthe pendulum θ₂ stays within 2° of\nthe unstable equilibrium [s]", False),
          ("tap_swing", "largest angle of the pendulum θ₂\nfrom the unstable equilibrium\nafter the disturbance [deg]", False),
          ("arm_swing", "furthest angle of the arm θ₁\nfrom its start [deg]", True)]
DURATION = 8.0                                                                     # s, of every closed-loop simulation here
SETS = [("on", BLUE, "o", "the NMPC predicts with the EKF's estimate of the length factor (\"Estimate length factor\" on)"),
        ("off", ORANGE, "D", "the NMPC predicts with the nominal length (\"Estimate length factor\" off)")]

table = json.load(open(sys.argv[1]))
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "text.color": TEXT, "axes.labelcolor": TEXT,
                     "xtick.color": SECONDARY, "ytick.color": TEXT, "axes.edgecolor": GRID})
fig, axes = plt.subplots(1, 3, figsize=(12.5, 5.2), sharey=True)
rows = list(PLANTS)
for ax, (key, label, log) in zip(axes, PANELS):
    for which, colour, marker, name in SETS:
        offset = -0.16 if which == "on" else 0.16
        marks = [(value, rows.index(plant) + offset, ended >= DURATION - 1e-9) for plant in rows
                 for value, ended in zip(table[plant][key][which], table[plant]["ended"][which])
                 if len(table[plant][key][which]) == len(table[plant]["ended"][which])]
        whole, short = [m for m in marks if m[2]], [m for m in marks if not m[2]]
        ax.scatter([m[0] for m in whole], [m[1] for m in whole], s=62, color=colour, marker=marker, edgecolors="white",
                   linewidths=1.2, zorder=3, label=name)
        if short:
            ax.scatter([m[0] for m in short], [m[1] for m in short], s=52, facecolors="white", marker=marker,
                       edgecolors=colour, linewidths=1.8, zorder=3,
                       label=f"the same, in a closed-loop simulation that ended at {table[rows[round(short[0][1] - offset)]]['ended'][which][0]:.2f} s: "
                             "the solver did not converge")
    for plant in rows:
        if not any(table[plant][key][which] for which, *_ in SETS):
            ax.text(0.5, rows.index(plant), "never within 2°, in both", transform=ax.get_yaxis_transform(), ha="center",
                    va="center", color=SECONDARY, fontsize=9)
    if log:
        ax.set_xscale("log")
        ax.set_xticks([50, 100, 200, 500, 1000, 2000], ["50", "100", "200", "500", "1000", "2000"])
        ax.minorticks_off()
        ax.axvline(360, color=SECONDARY, linewidth=1.5, linestyle=(0, (4, 3)), zorder=1, label="one whole turn of the arm, 360°")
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
fig.legend(handles, labels, loc="upper left", bbox_to_anchor=(0.01, 1.0), frameon=False, ncol=1, fontsize=10,
           handletextpad=0.4, borderaxespad=0.2)
fig.tight_layout(rect=(0, 0, 1, 0.80))
fig.savefig(sys.argv[2], dpi=170)
