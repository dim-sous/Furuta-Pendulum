"""The stress test's two figures. They describe; the findings file says what they mean (notes: figure conventions)."""
import pickle, sys; sys.path.insert(0, ".")
from words import said
import numpy as np, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
BLUE, ORANGE, INK, SOFT, GRID = "#257de0", "#f47230", "#191919", "#666666", "#e6e6e6"     # the chart skill's reference palette
plt.rcParams.update({"font.size": 10, "axes.edgecolor": SOFT, "axes.labelcolor": INK, "xtick.color": SOFT, "ytick.color": SOFT, "text.color": INK,
                     "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False, "figure.facecolor": "white", "axes.facecolor": "white"})
out = sys.argv[1] if len(sys.argv) > 1 else "."

# 1. the closed-loop objective of RTI against IPOPT's, every case in which both go through all three repeats
rows = [r for r in pickle.load(open("table.pkl", "rb")) if r["i"] < 33 and len(r["pairs"]) == 3 and not r["IPOPT"]["stops"] and not r["RTI"]["stops"] and not r["IPOPT"]["never"]]
fig, ax = plt.subplots(figsize=(7.6, 0.27 * len(rows) + 1.3))
for k, r in enumerate(rows):
    y = len(rows) - 1 - k
    ax.plot([-r["floor"], r["floor"]], [y, y], color="#b8b8b8", lw=5, solid_capstyle="butt", zorder=1, label="spread of the objective over the 3 repeats, the larger of the two solvers'" if k == 0 else None)
    ax.plot(r["pairs"], [y] * 3, "o", color=ORANGE, ms=5.5, mec="white", mew=0.8, zorder=3, label="RTI against IPOPT, one pair of closed-loop simulations" if k == 0 else None)
ax.axvline(0, color=SOFT, lw=0.8, zorder=0)
ax.set_xscale("symlog", linthresh=0.05, linscale=1.0); ax.set_xlim(-3, 20)
ticks = [-1, -0.1, 0, 0.1, 1, 10]; ax.set_xticks(ticks); ax.set_xticklabels([f"{t:g}" for t in ticks])
ax.set_yticks(range(len(rows))); ax.set_yticklabels([said(r["name"], symbols=False) for r in rows][::-1], fontsize=8.5, color=INK)
ax.set_xlabel("closed-loop objective with RTI relative to the one with IPOPT, minus 1 (%)"); ax.grid(axis="x", color=GRID, lw=0.8); ax.set_axisbelow(True)
ax.tick_params(axis="y", length=0); ax.spines["left"].set_visible(False)
ax.legend(loc="upper center", bbox_to_anchor=(0.3, -0.12 * 22 / len(rows)), ncol=1, fontsize=8.5)
fig.savefig(f"{out}/objective-rti-against-ipopt.png", dpi=170, bbox_inches="tight"); plt.close(fig)

# 2. the arm following a square wave of +-80 deg, without preview and with it
fig, axes = plt.subplots(3, 1, figsize=(7.6, 6.6), sharex=True, gridspec_kw=dict(height_ratios=[1.25, 1.25, 1]))
L = lambda i, s: pickle.load(open(f"out/{i:02d}-{s}-0.pkl", "rb"))
for ax, i, what in ((axes[0], 6, "no preview"), (axes[1], 7, "preview")):
    a, b = L(i, "IPOPT"), L(i, "RTI")
    ax.step(a["t"], np.rad2deg(a["ref"]), where="post", color=SOFT, lw=1.0, ls=(0, (4, 2)), label="reference of the arm")
    ax.plot(a["t"], np.rad2deg(a["x"][:, 0]), color=BLUE, lw=3.0, label="IPOPT"); ax.plot(b["t"], np.rad2deg(b["x"][:, 0]), color=ORANGE, lw=1.3, label="RTI")
    ax.set_ylabel(f"angle of the arm θ₁ (deg),\n{what}"); ax.grid(color=GRID, lw=0.8); ax.set_axisbelow(True)
axes[0].legend(loc="upper left", ncol=3, fontsize=8.5, bbox_to_anchor=(0.0, 1.17))
a, b = L(6, "IPOPT"), L(6, "RTI")
axes[2].step(a["t"], 1e3 * a["u"], where="post", color=BLUE, lw=3.0, label="IPOPT"); axes[2].step(b["t"], 1e3 * b["u"], where="post", color=ORANGE, lw=1.3, label="RTI")
axes[2].set_ylabel("input u (mN m),\nno preview"); axes[2].set_xlabel("time (s)"); axes[2].grid(color=GRID, lw=0.8); axes[2].set_xlim(0, 10)
fig.align_ylabels(axes); fig.savefig(f"{out}/arm-square-wave-80.png", dpi=170, bbox_inches="tight"); plt.close(fig)
print("drawn")
