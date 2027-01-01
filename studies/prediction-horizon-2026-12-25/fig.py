import os, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
names = {"N": "Simulation N", "B": "Simulation B", "Afree": "Simulation A-free", "A": "Simulation A"}
colours = {0.5: "#d1761f", 1.0: "#2a6fbb", 1.5: "#5b5b5b"}
fig, axes = plt.subplots(2, 2, figsize=(9, 6.6), sharex=True, sharey=True, layout="constrained")
for ax, (c, name) in zip(axes.flat, names.items()):
    for H, col in colours.items():
        for a in (0, 1, 2):
            p = f"hz/{c}_{H}_{a}.npz"
            if not os.path.exists(p): continue
            X = np.load(p)["X"]; t = np.arange(len(X)) * .005
            ax.plot(t, np.abs(np.rad2deg(X[:, 1] % (2*np.pi)) - 180), color=col, lw=1.3, alpha=.8)
            if len(X) < 301: ax.plot(t[-1], np.abs(np.rad2deg(X[-1, 1] % (2*np.pi)) - 180), "x", color=col, ms=9, mew=2)
    ax.text(.98, .95, name, transform=ax.transAxes, ha="right", va="top", fontsize=11)
    ax.set(ylim=(0, 182), xlim=(0, 1.52), yticks=range(0, 181, 45)); ax.grid(alpha=.25); ax.spines[["top", "right"]].set_visible(False)
h = [plt.Line2D([], [], color=c, lw=2, label=f"prediction horizon {H} s") for H, c in colours.items()]
h.append(plt.Line2D([], [], color="k", marker="x", ls="", ms=8, mew=2, label="instant at which the solver does not converge"))
fig.legend(handles=h, loc="outside upper center", ncol=2, frameon=False)
fig.supxlabel("time t [s]"); fig.supylabel("angle of the pendulum θ$_2$, distance from the unstable equilibrium [deg]")
fig.savefig("../prediction-horizon.png", dpi=200)
