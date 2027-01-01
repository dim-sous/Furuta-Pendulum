"""Draws what the prototype measured: for the estimator as it is and for each mistake made on purpose, the largest
difference from the filter written out from the maths page. Usage: PYTHONPATH=S uv run --no-sync python S/figure.py S/prototype-1ms.json S/mistakes.png"""
import json
import sys
import textwrap

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from labels import LABELS

BLUE, ORANGE, TEXT, SECOND, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6"   # the chart skill's palette
EDGE, TOLERANCE = 1e6, 1e-6


def power(v):
    """1e-06 -> 1e-6, 9e+76 -> 9e76."""
    mantissa, exponent = f"{v:.0e}".split("e")
    return f"{mantissa}e{int(exponent)}"


r = json.load(open(sys.argv[1]))
assert set(r["mistakes"]) == set(LABELS), set(r["mistakes"]) ^ set(LABELS)
rows = sorted((max(v["differences"].values()), LABELS[k]) for k, v in r["mistakes"].items())
over = r["as_it_is"]["differences"]["over_records"]

names = ["the estimator as it is", *(name for _, name in rows)]
fig, ax = plt.subplots(figsize=(8.6, 0.37 * len(names) + 2.6), dpi=150)
inside = [(y, v) for y, (v, _) in enumerate(rows, start=1) if v <= EDGE]
beyond = [(y, v) for y, (v, _) in enumerate(rows, start=1) if v > EDGE]
ax.axvline(TOLERANCE, color=SECOND, linewidth=1.5, dashes=(6, 4), zorder=1,
           label=f"tolerance proposed for the test: {power(TOLERANCE)}")
ax.plot(over, [0] * len(over), "s", color=ORANGE, markersize=8, markeredgecolor="white", markeredgewidth=1.5, zorder=3,
        label=f"the estimator as it is, on each of {len(over)} records (the marks overlap)")
ax.plot([v for _, v in inside], [y for y, _ in inside], "o", color=BLUE, markersize=8, markeredgecolor="white",
        markeredgewidth=1.5, zorder=3, label=f"the estimator with one mistake made on purpose, on the record of the test")
ax.plot([EDGE] * len(beyond), [y for y, _ in beyond], ">", color=BLUE, markersize=9, markeredgecolor="white",
        markeredgewidth=1.5, zorder=3, clip_on=False,
        label="the same, larger than the axis shows: " + ", ".join(power(v) for _, v in beyond))
ax.set_xscale("log")
ax.set_xlim(1e-10, EDGE)
ax.set_ylim(len(names) - 0.4, -0.6)
ax.set_yticks(range(len(names)), [textwrap.fill(name, 46) for name in names], fontsize=10.5, color=TEXT, linespacing=0.95)
ax.set_xticks([10.0**e for e in range(-9, 7, 3)])
ax.set_xticks([10.0**e for e in range(-10, 7)], minor=True)
ax.set_xticklabels([], minor=True)
ax.tick_params(axis="x", labelsize=10.5, colors=TEXT)
ax.tick_params(axis="both", which="both", length=0)
ax.grid(axis="x", which="both", color=GRID, linewidth=1, zorder=0)
ax.grid(axis="y", color=GRID, linewidth=0.5, zorder=0)
ax.set_axisbelow(True)
for side in ("top", "right", "left"):
    ax.spines[side].set_visible(False)
ax.spines["bottom"].set_color(GRID)
ax.set_xlabel("largest difference from the filter written out from the maths page,\n"
              f"over the four cases and the {r['calls']} sampling instants [–]\n"
              "(the estimate x̂ in its own standard deviations; the covariance P over √(P_ii P_jj);\n"
              "NIS and log p over 1 + their size)", fontsize=10.5, color=TEXT, labelpad=10, loc="right")
fig.legend(loc="upper left", bbox_to_anchor=(0.02, 0.995), fontsize=10.5, frameon=False, labelcolor=TEXT)
fig.tight_layout(rect=(0, 0, 1, 1 - 1.25 / fig.get_figheight()))
fig.savefig(sys.argv[2])
print("drawn", sys.argv[2], "rows", len(names), "records", f"{min(over):.2e} to {max(over):.2e}",
      "smallest mistake", f"{rows[0][0]:.1e}", rows[0][1], "beyond the axis", beyond)
