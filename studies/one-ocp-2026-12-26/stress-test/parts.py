"""Where the closed-loop objective accrues: its four terms, and before and after given times. usage: parts.py case [case ...]"""
import sys, pickle; sys.path.insert(0, "/home/dsous/code/learning/toys/Furuta Pendulum")
import numpy as np, config as c
N = c.NMPC
for i in map(int, sys.argv[1:]):
    for s in ("IPOPT", "RTI"):
        for tag in ("", "_inf5") if s == "RTI" else ("",):
            r = pickle.load(open(f"out/{i:02d}-{s}-0{tag}.pkl", "rb")); t, x, u, ref = r["t"], r["x"], r["u"], r["ref"]
            terms = dict(pendulum=N["q_pendulum"] * 2 * (1 + np.cos(x[:, 1])), arm=N["q_arm"] * 2 * (1 - np.cos(x[:, 0] - ref)), input=N["r"] * u**2, change=N["r_change"] * np.diff(np.r_[0, u])**2)
            up = np.rad2deg(np.abs((x[:, 1] % (2 * np.pi)) - np.pi)); turns = (x[:, 1].max() - x[:, 1].min()) / (2 * np.pi)
            total = sum(terms.values()); edges = [0, 0.5, 1, 1.5, 2, 4, 7, 10]
            print(f"{i:02d} {s:5s}{tag:5s} {r['name'][:30]:30s} J {r['J']:8.2f} = " + ", ".join(f"{k} {N['period'] * v.sum():7.2f}" for k, v in terms.items()) +
                  " | by time span [s]: " + ", ".join(f"{a:g}-{b:g}: {N['period'] * total[(t >= a) & (t < b)].sum():6.1f}" for a, b in zip(edges, edges[1:])) +
                  f" | arm: largest {np.rad2deg(np.abs(x[:, 0])).max():6.1f} deg; pendulum: range {np.rad2deg(x[:, 1].min()):7.1f} to {np.rad2deg(x[:, 1].max()):7.1f} deg, at the end {np.rad2deg(x[-1, 1]):7.1f}; input at a bound in {100 * np.mean(np.isclose(np.abs(u), np.abs(u).max(), atol=1e-6)):.0f} % of the samples")
