"""The local contraction rate of the Gauss-Newton SQP step at IPOPT's plan: the spectral radius of I - Mr^-1 Hr on the
null space of the active constraints (M: the Hessian the QP uses, H: the exact Hessian of the Lagrangian)."""
import sys, os
sys.path.insert(0, os.environ["ROOT"])
import numpy as np, casadi as ca, scipy.linalg as sl, config as c, ocp
d = np.deg2rad; N = 50
which = sys.argv[1]
k = dict(arm=dict(min=d(-5), max=d(14)), pendulum=dict(min=d(100), max=d(186)), terminal=dict(weight=1., constraint=True), length=True, disturbance=True, push_tau=.05)
if which == "noset": k["terminal"] = dict(weight=1., constraint=False)
if which == "nolimits": k |= dict(arm=c.NMPC["arm"], pendulum=c.NMPC["pendulum"])
if which == "noextra": k |= dict(length=False, disturbance=False); k.pop("push_tau")
settings = {key: v for key, v in (c.NMPC | dict(horizon=N * .005) | k).items() if key not in ("solver", "options", "preview")}
P = ocp.problem(**settings)
x = np.array([.1, d(165), -.5, 2.0]); refs = [0.5 - 2 * j * .005 for j in range(N + 1)]
v = dict(state=x, previous_input=0., references=refs) | (dict(length=1.1) if k.get("length") else {}) | (dict(disturbance=.004) if k.get("disturbance") else {})
p = P.pack(**v); low, high = P.bounds(p)
solver = ca.nlpsol("s", "ipopt", dict(x=P.w, p=P.p, f=P.cost, g=P.g), {"print_time": False, "ipopt": dict(tol=1e-11, bound_relax_factor=0.0, print_level=0, sb="yes", max_iter=3000)})
sol = solver(x0=P.guess(p), p=p, lbx=low, ubx=high, lbg=P.g_low, ubg=P.g_high)
w, lg, lx = (np.asarray(sol[key]).ravel() for key in ("x", "lam_g", "lam_x"))
lam = ca.MX.sym("lam", P.g.numel()); J = ca.jacobian(P.y, P.w)
f = ca.Function("f", [P.w, P.p, lam], [ca.hessian(P.cost + ca.dot(lam, P.g), P.w)[0], J.T @ P.W @ J, ca.jacobian(P.g, P.w)])
H, M, A = (np.asarray(ca.DM(out)) for out in f(w, p, lg))
tight = (P.g_low == P.g_high) | (np.abs(lg) > 1e-7)
held = (low == high) | (np.abs(lx) > 1e-7); free = ~held
Z = sl.null_space(A[tight][:, free])
def rho(M):
    Mr, Hr = Z.T @ M[np.ix_(free, free)] @ Z, Z.T @ H[np.ix_(free, free)] @ Z
    return np.abs(np.linalg.eigvals(np.eye(len(Mr)) - np.linalg.solve(Mr, Hr))).max(), np.linalg.eigvalsh((Mr + Mr.T) / 2).min(), np.linalg.eigvalsh((Hr + Hr.T) / 2).min()
out = f"{which:9s} {solver.stats()['return_status']}: active constraints {int(tight.sum())} of {len(tight)} rows, {int(held.sum())} bounds; dimension left {Z.shape[1]}"
r, mmin, hmin = rho(M); out += f"\n   Gauss-Newton: rate {r:.3f} (smallest eigenvalue of the reduced Hessian: Gauss-Newton {mmin:.2e}, exact {hmin:.2e})"
if "terminal" in P.rows:
    row = int(P.rows["terminal"][0, 0]); lam_T = lg[row]
    T = ca.Function("T", [P.w, P.p], [ca.hessian(P.g[row], P.w)[0]])
    s_end, V = ocp._cost_to_go(P.P); xN = P.w[P.at["x"][N].tolist()]; Js = ca.jacobian(s_end(xN, P.p[P.parameters["references"]][N]), P.w)
    C = ca.Function("C", [P.w, P.p], [2 * Js.T @ ca.DM(V) @ Js])
    out += f"\n   multiplier of the terminal constraint {lam_T:.3f} (terminal weight {k['terminal']['weight']})"
    out += f"\n   + multiplier x exact curvature of the terminal constraint: rate {rho(M + lam_T * np.asarray(ca.DM(T(w, p))))[0]:.3f}"
    out += f"\n   + multiplier x its convex part, 2 Js' V Js: rate {rho(M + lam_T * np.asarray(ca.DM(C(w, p))))[0]:.3f}"
print(out)
