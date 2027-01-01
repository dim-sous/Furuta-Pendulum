"""Two figures for the proposal on issue #20. Usage: python proposal_figures.py [folder]

Figure 1: which option makes the solver converge, on one OCP and in closed-loop simulations.
Figure 2: Newton iterations of the closed-loop simulations in which the solver converges in every OCP.
The data are those of FINDINGS.md, 2026-12-24 (tables 3 and 4), and of the saved closed-loop simulations
(summary2.py on runs2), measured on commit f6cb4b1.
"""
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
INK, INK2, AXIS, GRID = "#191919", "#666666", "#c2c2c2", "#e8e8e8"
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"     # the chart palette's first three slots, validated on white
plt.rcParams.update({"font.size": 11.5, "font.family": "DejaVu Sans", "text.color": INK, "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.edgecolor": AXIS, "axes.linewidth": 1})

# ---- Figure 1. Y converges, S converges for some of the variants tried, N does not converge, - not tried.
ROWS = [("warm start\n(the method used now)",                                   "NN" "YNNN"),
        ("continuation in the initial state",                                   "YY" "YYYN"),
        ("penalty on the dynamic constraints",                                  "SS" "----"),
        ("SQP, the solvers of CasADi",                                          "NN" "----"),
        ("settings of IPOPT's line search and of\nits update of the barrier parameter μ", "SN" "----"),
        ("initial guess: the warm start, its state\ntrajectory from an open-loop simulation", "YY" "YYYN")]
COLS = ["A, at\nt = 0.560 s", "B, at\nt = 0.670 s", "N", "A", "A2", "B"]
X = [0, 1.7, 3.6, 4.6, 5.6, 6.6]
fig, ax = plt.subplots(figsize=(7.2, 5.4), dpi=200)
def style(kind):
    kw = dict(marker="o", markersize=15, markeredgewidth=2, markeredgecolor=BLUE, linestyle="")
    if kind == "Y": return dict(markerfacecolor=BLUE, **kw)
    if kind == "N": return dict(markerfacecolor="white", **kw)
    if kind == "S": return dict(fillstyle="left", markerfacecolor=BLUE, markerfacecoloralt="white", **kw)
    return dict(marker="_", markersize=15, markeredgewidth=2, markeredgecolor=AXIS, linestyle="")
def mark(x, y, kind): ax.plot([x], [y], clip_on=False, **style(kind))
for r, (name, cells) in enumerate(ROWS):
    if r: ax.axhline(r - 0.5, color=GRID, linewidth=1, zorder=0)
    for x, k in zip(X, cells): mark(x, r, k)
ax.set_yticks(range(len(ROWS)), [n for n, _ in ROWS]); ax.set_ylim(len(ROWS) - 0.5, -0.5)
ax.set_xticks(X, COLS); ax.set_xlim(-0.8, 7.1); ax.xaxis.tick_top(); ax.tick_params(length=0, pad=6)
for s in ax.spines.values(): s.set_visible(False)
ax.text(0.85, -1.62, "one OCP\nof simulation", ha="center", va="bottom", color=INK, fontsize=11.5)
ax.text(5.1, -1.62, "closed-loop simulation of 1.5 s,\nthree repeats, simulation", ha="center", va="bottom", color=INK, fontsize=11.5)
ax.plot([-0.6, 2.3], [-1.52, -1.52], color=AXIS, linewidth=1, clip_on=False)
ax.plot([3.2, 7.0], [-1.52, -1.52], color=AXIS, linewidth=1, clip_on=False)
h = [plt.Line2D([], [], **style(k)) for k in "YSN-"]
fig.legend(handles=h, labels=["the solver converges (closed loop: in every OCP of the three repeats)",
                              "the solver converges for some of the variants tried, not for all",
                              "the solver does not converge (closed loop: in one OCP of each repeat)",
                              "not tried"],
           loc="upper left", bbox_to_anchor=(0.02, 0.05), frameon=False, fontsize=10.5, handletextpad=0.6, labelspacing=0.7)
fig.savefig(f"{OUT}/options-convergence.png", bbox_inches="tight", facecolor="white"); plt.close(fig)

# ---- Figure 2. Newton iterations after the first OCP; only closed-loop simulations with no OCP left unconverged.
IT = {"N": {"warm start": (821, 814, 822), "open-loop simulation": (1230, 1201, 1211), "continuation": (821, 814, 822)},
      "A": {"open-loop simulation": (4161, 4203, 4275), "continuation": (3214, 3201, 3205)},
      "A2": {"open-loop simulation": (3724, 3783, 3831), "continuation": (4656, 4652, 14340)}}
SERIES = {"warm start": (BLUE, "initial guess: warm start (the method used now)"),
          "open-loop simulation": (ORANGE, "initial guess: the warm start, its state trajectory\nfrom an open-loop simulation"),
          "continuation": (AQUA, "warm start, then continuation in the initial state\nwhere the solver does not converge")}
fig, ax = plt.subplots(figsize=(6.4, 4.4), dpi=200)
yt, yl, y = [], [], 0
for sim, d in IT.items():
    y0 = y
    for name in SERIES:
        if name not in d: continue
        v = d[name]; ax.plot([min(v), max(v)], [y, y], color=SERIES[name][0], linewidth=2, solid_capstyle="round", zorder=2)
        ax.plot(v, [y] * 3, marker="o", linestyle="", markersize=9, markerfacecolor=SERIES[name][0],
                markeredgecolor="white", markeredgewidth=1.5, zorder=3)
        y += 1
    yt.append((y0 + y - 1) / 2); yl.append(f"simulation {sim}"); y += 0.8
ax.set_yticks(yt, yl); ax.set_ylim(y - 0.3, -0.7); ax.set_xlim(0, 15500)
ax.set_xlabel("Newton iterations after the first OCP, in one closed-loop\nsimulation of 1.5 s (one dot for each of three repeats)")
for s in ("top", "right", "left"): ax.spines[s].set_visible(False)
ax.grid(axis="x", color=GRID, linewidth=1); ax.set_axisbelow(True); ax.tick_params(length=0)
ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{int(v):,}"))
fig.legend(handles=[plt.Line2D([], [], marker="o", linestyle="", markersize=9, color=c) for c, _ in SERIES.values()],
           labels=[l for _, l in SERIES.values()], loc="upper left", bbox_to_anchor=(0.08, -0.07), frameon=False, fontsize=10.5, labelspacing=0.7)
fig.savefig(f"{OUT}/options-newton-iterations.png", bbox_inches="tight", facecolor="white"); plt.close(fig)
