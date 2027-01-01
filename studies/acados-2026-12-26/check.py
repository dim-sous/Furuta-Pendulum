"""acados' optimality residuals at IPOPT's solutions"""
from ocp import *; d = np.load(S + "/ac/ipopt.npz"); s = build("check_sqp", sqp=True, regularize="NO_REGULARIZE"); out, cost = [], []
for k in range(1, len(d["w"])):
    w, g, b = d["w"][k], d["lam_g"][k], d["lam_x"][k]; X, U = w[:4 * N + 4].reshape(-1, 4), w[4 * N + 4:]; up = d["w"][k - 1][4 * N + 4]
    Z = np.c_[X, np.r_[up, U]]; dU = np.diff(np.r_[up, U]); G = g.reshape(-1, 4)
    x, ref = ca.SX.sym("x", 5), 0
    if k == 1:
        P, _ = control._terminal(T, 3, C["friction_arm"], C["friction_pend"], (C["q_arm"], C["q_pendulum"], 0, 0), C["r"], C["r_change"], C["u_min"], C["u_max"], C["rate"], False)
        grad = ca.Function("grad", [x], [ca.gradient(control._cost_to_go(P, x[:4], x[4], 0), x)[4]])
    pi5 = np.r_[-2 * T * C["r_change"] * dU[1:], float(grad(Z[-1]))]; lu = b[4 * N + 4:]
    x0 = np.r_[G[0], 2 * T * C["r_change"] * dU[0]]; lam = np.r_[max(-lu[0], 0), np.maximum(-x0, 0), max(lu[0], 0), np.maximum(x0, 0), np.c_[np.maximum(-lu[1:], 0), np.maximum(lu[1:], 0)].ravel()]
    s.set(0, "lbx", Z[0]); s.set(0, "ubx", Z[0]); s.set_flat("x", Z.ravel()); s.set_flat("u", U); s.set_flat("pi", np.c_[-G[1:], pi5].ravel()); s.set_flat("lam", lam)
    out.append(s.get_residuals(recompute=True)); cost.append(s.get_cost() / d["J"][k] - 1)
out = np.array(out); print("OCPs", len(out), "\nlargest residual over them: stationarity %.1e, dynamics %.1e, inequalities %.1e, complementarity %.1e" % tuple(out.max(0)), "\nmedian", np.median(out, 0), "\nobjective function against IPOPT's, largest relative difference %.1e" % np.abs(cost).max())
