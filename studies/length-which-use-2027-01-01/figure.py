"""The figure of this study: for the pendulum's length 0.7 and 1.3 times the system model's, three numbers of the
closed-loop simulations of the four cases, with the weight of the terminal cost 1: both system models nominal
("Estimate length factor" off), the EKF alone estimating the length factor, the NMPC alone predicting with the true
factor, and both ("Estimate length factor" on). Colour says which length the NMPC predicts with, and the mark's shape
says whether the EKF estimates the factor. Every repeat is drawn as its own filled mark, the three of a case one above
the other. A ring is the first repeat made again with the integration step of the simulated plant and of the EKF
halved, where use.py has read it. A case whose records end before the number exists has a line of text in its place,
which says when they end.
Usage: uv run --no-sync python <this file> <the json of use.py> <the png to write>"""
import json
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.legend_handler import HandlerTuple
from matplotlib.lines import Line2D

BLUE, ORANGE, TEXT, SECONDARY, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6"
LENGTHS = {"0.7": "pendulum 30 % shorter\nthan in the system model", "1.3": "pendulum 30 % longer\nthan in the system model"}
# the case in the json -> (the tick's text, colour: the NMPC's length, mark: the EKF's system model)
CASES = {"both nominal (off)": ("neither\n(\"Estimate length factor\" off)", ORANGE, "D"),
         "the EKF alone": ("the EKF alone\nestimates the factor", ORANGE, "o"),
         "the NMPC alone": ("the NMPC alone\nhas the true factor", BLUE, "D"),
         "both (on)": ("both\n(\"Estimate length factor\" on)", BLUE, "o")}
SPREAD = (-0.17, 0.0, 0.17)                         # the three repeats of a case, one above the other

table = json.load(open(sys.argv[1]))
early = {row: table[row]["covered"] for row in LENGTHS if table[row]["covered"] < 1}
PANELS = [("for_good", "time from which the angle of\nthe pendulum θ₂ stays within 2° of\nthe unstable equilibrium [s]"),
          ("tap_swing", "largest angle of the pendulum θ₂\nfrom the unstable equilibrium\nafter the disturbance [deg]"),
          ("speed_rms_common", "RMS estimation error of the\nangular velocity of the pendulum θ̇₂\nover the first second [deg/s]"
           + "".join(f"\n({LENGTHS[row].split(chr(10))[0].removeprefix('pendulum ')}: over the first {covered:.3f} s)"
                     for row, covered in early.items()))]

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "text.color": TEXT, "axes.labelcolor": TEXT,
                     "xtick.color": SECONDARY, "ytick.color": TEXT, "axes.edgecolor": GRID})
fig, axes = plt.subplots(2, 3, figsize=(12.5, 6.6), sharex="col", sharey=True)
cases = list(CASES)
for row, (factor, name) in enumerate(LENGTHS.items()):
    for ax, (key, label) in zip(axes[row], PANELS):
        for at, (case, (_, colour, marker)) in enumerate(CASES.items()):
            values = table[factor][key][case]
            marks = [(value, at + SPREAD[repeat]) for repeat, value in enumerate(values) if value is not None]
            ax.scatter([m[0] for m in marks], [m[1] for m in marks], s=62, color=colour, marker=marker, edgecolors="white",
                       linewidths=1.2, zorder=3)
            again = table["halved"].get(f"{case}, {factor}", {}).get("8")
            if again and again.get(key) is not None:
                ax.scatter([again[key]], [at + SPREAD[0]], s=150, facecolors="none", edgecolors=colour, marker=marker,
                           linewidths=1.3, zorder=4)
            ended = table[factor]["ended"][case]
            if all(value is None for value in values):                      # no number: say when the records end
                said = (f"the three simulations end at {ended[0]:.3f} s" if max(ended) - min(ended) < 1e-9 else
                        f"the three simulations end at {min(ended):.3f} to {max(ended):.3f} s")
                ax.text(0.03, at, said, transform=ax.get_yaxis_transform(), va="center", ha="left", fontsize=9,
                        color=SECONDARY)
        ax.set_xlim(left=0)
        ax.grid(axis="x", color=GRID, linewidth=0.8, zorder=0)
        ax.set_axisbelow(True)
        for side in ("top", "right", "left"):
            ax.spines[side].set_visible(False)
        ax.tick_params(axis="y", length=0)
        for line in range(len(cases) - 1):
            ax.axhline(line + 0.5, color=GRID, linewidth=0.6, zorder=0)
        if row == len(LENGTHS) - 1:
            ax.set_xlabel(label)
    axes[row][0].set_yticks(range(len(cases)), [CASES[case][0] for case in cases])
    axes[row][0].set_ylabel(name, labelpad=12)
axes[0][0].set_ylim(len(cases) - 0.5, -0.5)
for ax in axes.flat:                                # room on the right of the furthest mark
    ax.set_xlim(0, ax.get_xlim()[1] * 1.04)



def mark(colour, marker, hollow=False):
    """One mark for the legend: filled as a closed-loop simulation is drawn, or hollow as a ring."""
    return Line2D([], [], linestyle="none", marker=marker, markersize=10 if hollow else 8,
                  markeredgewidth=1.3 if hollow else 1.2, markerfacecolor="none" if hollow else colour,
                  markeredgecolor=colour if hollow else "white")


handles = [(mark(ORANGE, "D"), mark(ORANGE, "o")), (mark(BLUE, "D"), mark(BLUE, "o")),
           (mark(ORANGE, "D"), mark(BLUE, "D")), (mark(ORANGE, "o"), mark(BLUE, "o")),
           (mark(ORANGE, "D", True), mark(ORANGE, "o", True), mark(BLUE, "D", True), mark(BLUE, "o", True))]
labels = ["orange: the NMPC predicts with the nominal length of the pendulum",
          "blue: the NMPC predicts with the length factor (the EKF's estimate of it, or the true factor where the EKF has none)",
          "diamond: the EKF's system model has the nominal length",
          "circle: the EKF estimates the length factor",
          "ring: the first of the three again, with the integration step of the simulated plant and of the EKF halved"]
fig.legend(handles, labels, loc="upper left", bbox_to_anchor=(0.01, 1.0), frameon=False, ncol=1, fontsize=10,
           handletextpad=0.6, borderaxespad=0.2, handler_map={tuple: HandlerTuple(ndivide=None, pad=0.6)}, handlelength=5.2)
fig.tight_layout(rect=(0, 0, 1, 0.83))
fig.savefig(sys.argv[2], dpi=170)
