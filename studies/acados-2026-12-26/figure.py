"""CPU time of an OCP and closed-loop cost, for each solver version; from the saved closed-loop simulations. usage: figure.py runs_folder out.png"""
import pickle, sys, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
folder, out = sys.argv[1:3]; load = lambda *k: pickle.load(open(f"{folder}/{'_'.join(map(str, k))}.pkl", "rb"))
names = dict(ipopt="IPOPT, to convergence\n(the NMPC now)", sqp="SQP, to convergence", as_rti_1="advanced-step RTI, level D,\nexact Hessian, projected", rti_project="RTI, exact Hessian,\nprojected", rti_mirror="RTI, exact Hessian,\nmirrored", rti_gn="RTI, Gauss-Newton\nHessian")
ink, grey, line = "#191919", "#666666", "#e7e7e7"; col = ["#257de0", sys.argv[3], sys.argv[4]]
plt.rcParams.update({"font.size": 10, "text.color": ink, "axes.labelcolor": grey, "xtick.color": grey, "ytick.color": ink, "axes.edgecolor": line})
fig, (a, b) = plt.subplots(1, 2, figsize=(11.5, 5.2), sharey=True, layout="constrained"); y = np.arange(len(names))[::-1]
for i, v in zip(y, names):
    m = [np.median([load(f"time{r}", v, case, 0)["wall"][1:] for r in range(1, 6)], 0) for case in ("tap", "step")]; mean, top = np.mean(np.concatenate(m)), max(map(np.max, m)); print(v, round(mean, 2), round(top, 2))
    a.plot([mean, top], [i, i], color=col[0], lw=2, zorder=2); a.plot(mean, i, "o", ms=9, color=col[0], zorder=3, label="mean" if i == y[0] else None); a.plot(top, i, "o", ms=9, mfc="white", mec=col[0], mew=2, zorder=3, label="largest" if i == y[0] else None)
    a.annotate(f"{mean:.1f}", (mean, i), (0, 9), textcoords="offset points", ha="center", color=grey, fontsize=9); a.annotate(f"{top:.1f}", (top, i), (0, 9), textcoords="offset points", ha="center", color=grey, fontsize=9)
a.axvline(5, color=ink, lw=1.2, ls="--", label="sampling time"); a.set_xscale("log"); a.set_xlim(.3, 100); a.set_xticks([.5, 1, 2, 5, 10, 20, 50], ["0.5", "1", "2", "5", "10", "20", "50"]); a.minorticks_off(); a.set_xlabel("CPU time of one OCP after the first [ms]")
def cost(o, case): return o["J"][-1] - (0 if case == "swing" else o["J"][np.searchsorted(o["at"], 5.0) - 1])
for (case, label), color, off in zip(dict(swing="swing-up from hanging, 0 to 10 s", step="45° step of the arm reference, 5 to 10 s", tap="tap of 20 mN m, 5 to 7 s").items(), col, (.22, 0, -.22)):
    base = np.mean([cost(load("perf", "ipopt", case, r), case) for r in range(5)])
    for i, v in zip(y, names): b.plot([100 * (cost(load("perf", v, case, r), case) / base - 1) for r in range(5)], [i + off] * 5, "o", ms=8, color=color, mec="white", mew=1, label=label if i == y[0] else None)
b.axvline(0, color=ink, lw=1.2, ls="--", label="mean of the NMPC now"); b.set_xlabel("closed-loop cost against the mean of the NMPC now [%]"); a.set_yticks(y, names.values()); a.set_ylim(-.6, len(names) - .4)
for ax in (a, b): ax.grid(axis="x", color=line, lw=.8); ax.set_axisbelow(True); ax.tick_params(length=0); [ax.spines[k].set_visible(False) for k in ("top", "right", "left")]
for ax, n in ((a, 3), (b, 2)): ax.legend(frameon=False, ncols=n, loc="lower center", bbox_to_anchor=(.5, 1), fontsize=9, labelcolor=grey)
fig.savefig(out, dpi=150, facecolor="white")
