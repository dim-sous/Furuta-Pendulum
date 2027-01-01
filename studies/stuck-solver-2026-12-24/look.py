import sys, pickle, numpy as np, casadi as ca
case = sys.argv[1]; d = pickle.load(open(case, "rb")); st = d["settings"]
bad, prev = d["solves"][-1], d["solves"][-2]
new = pickle.load(open(case.replace(".pkl", ".cold.sol"), "rb"))
n = 100; m = 4 * (n + 1)
free = len(bad["inputs"]["x0"]) - m
umin, umax = bad["inputs"]["lbx"][m], bad["inputs"]["ubx"][m]
np.set_printoptions(precision=4, suppress=True, linewidth=200)
print("free torques:", free, "limits", umin, umax, "p =", bad["inputs"]["p"])
nlp = ca.external("nlp", d["library"]["path"])
def show(name, w, lam_x=None, lam_g=None):
    X, U = w[:m].reshape(n + 1, 4), w[m:]
    f, g = nlp(w, bad["inputs"]["p"]); g = np.asarray(g).ravel()
    dev = np.rad2deg((X[:, 1] - np.pi + np.pi) % (2 * np.pi) - np.pi)
    print(f"\n{name}: cost {float(f):.3f}; pendulum from upright at end {dev[-1]:.1f} deg, closest {np.abs(dev).min():.1f} deg at node {np.abs(dev).argmin()}")
    print("  torques:", U)
    print("  on upper limit:", np.where(U > umax - 1e-6)[0], " on lower:", np.where(U < umin + 1e-6)[0])
    if len(g) > m:
        du = g[m:]; lo, hi = bad["inputs"]["lbg"][m], bad["inputs"]["ubg"][m]
        print("  rate on upper:", np.where(du > hi - 1e-6)[0], " on lower:", np.where(du < lo + 1e-6)[0])
    print(f"  violation: x0 {np.abs(g[:4]).max():.3g} (per state {g[:4]}), continuity max {np.abs(g[4:m]).max():.3g} at interval {np.abs(g[4:m]).reshape(n,4).max(1).argmax()}")
    if lam_x is not None:
        print("  torque bound multipliers:", lam_x[m:])
        print("  continuity multipliers, max |.|:", np.abs(lam_g[:m]).max(), " rate multipliers:", lam_g[m:])
show("old plan (previous solve's answer, with this solve's p)", prev["x"], prev["lam_x"], prev["lam_g"])
show("start of the stuck solve (old plan shifted)", bad["inputs"]["x0"], bad["inputs"]["lam_x0"], bad["inputs"]["lam_g0"])
show("new best plan (cold options)", new["x"], new["lam_x"], new["lam_g"])
x_old1 = prev["x"][4:8]; print("\npredicted state for this sample:", x_old1, " met (EKF):", bad["inputs"]["p"][:4], " diff:", bad["inputs"]["p"][:4]-x_old1)
