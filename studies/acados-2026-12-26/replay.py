"""SQP on the recorded OCPs, each from the warm start IPOPT had: does it converge, to the same input, in how many iterations and how long. usage: replay.py name '{options}'"""
import json; from ocp import *; name, opt = sys.argv[1], json.loads(sys.argv[2]); d = np.load(S + "/ac/ipopt.npz"); its = opt.pop("iters", 100)
s = build("sqp_" + name, sqp=True, nlp_solver_max_iter=its, **opt); W, G, B = d["w"], d["lam_g"], d["lam_x"]; m = 4 * N + 4
def load(k, prev):
    """the OCP at sampling instant k, started from IPOPT's solution of OCP `prev`, shifted when prev = k - 1"""
    sh = lambda a: np.r_[a[1:], a[-1:]] if prev == k - 1 else a
    X, U, L, bu = sh(W[prev][:m].reshape(-1, 4)), sh(W[prev][m:]), sh(G[prev].reshape(-1, 4)), sh(B[prev][m:]); up = W[k - 1][m]; x0 = np.r_[W[k][:4], up]
    Z = np.c_[X, np.r_[up, U]]; dU = np.diff(np.r_[up, U]); pi5 = np.r_[-2 * T * C["r_change"] * dU[1:], 0]; g0 = np.r_[L[0], 2 * T * C["r_change"] * dU[0]]
    s.set(0, "lbx", x0); s.set(0, "ubx", x0); s.set_flat("x", Z.ravel()); s.set_flat("u", U); s.set_flat("pi", np.c_[-L[1:], pi5].ravel())
    s.set_flat("lam", np.r_[max(-bu[0], 0), np.maximum(-g0, 0), max(bu[0], 0), np.maximum(g0, 0), np.c_[np.maximum(-bu[1:], 0), np.maximum(bu[1:], 0)].ravel()])
rows = []
for k in range(1, len(W)):
    load(k, k - 1); st = s.solve(); n = int(s.get_stats("sqp_iter")); rows.append((st, n, 1e3 * s.get_stats("time_tot"), s.get_flat("u")[0] - W[k][m], s.get_cost() / d["J"][k] - 1, 1e3 * s.get_stats("time_lin"), 1e3 * s.get_stats("time_qp"), 1e3 * s.get_stats("time_reg"), np.sum(s.get_stats("qp_iter"))))
a = np.array(rows); ok = a[:, 0] == 0; up = np.arange(1, len(W)) * T >= 1.0; g = a[ok]
line = f"{name:28s} converged {100 * ok[~up].mean():4.0f} % before 1 s, {100 * ok[up].mean():4.0f} % after; "
if ok.any(): line += f"iterations median {np.median(g[:, 1]):.0f}, largest {g[:, 1].max():.0f}; |du| median {np.median(abs(g[:, 3])):.0e} largest {abs(g[:, 3]).max():.0e} N m; "
line += f"ms per iteration {a[:, 2].sum() / max(a[:, 1].sum(), 1):.2f} (linearize {a[:, 5].sum() / a[:, 1].sum():.2f}, QP {a[:, 6].sum() / a[:, 1].sum():.2f}, regularize {a[:, 7].sum() / a[:, 1].sum():.2f}), QP iterations {a[:, 8].sum() / a[:, 1].sum():.1f}"
X0 = np.r_[W[0][:4], 0]; Zl = np.c_[np.linspace(W[0][:4], [0, control._aim(W[0][1], np.pi, -np.inf, np.inf), 0, 0], N + 1), np.zeros(N + 1)]
s.reset(); s.set(0, "lbx", X0); s.set(0, "ubx", X0); s.set_flat("x", Zl.ravel()); s.options_set("nlp_solver_max_iter", its); st = s.solve()
print(line + f"; straight line: status {st}, {s.get_stats('sqp_iter')} iterations, J {s.get_cost():.3f} (IPOPT {d['J'][0]:.3f}), residuals {np.array2string(s.get_residuals(), precision=0)}")
