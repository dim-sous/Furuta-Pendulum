"""Jacobian and exact Hessian of one stage (5 ms, 3 RK4 steps): by CasADi, as the project's NMPC has it, and from the sensitivities of each RK4 evaluation."""
import subprocess, sys, time; S = sys.argv[1]; sys.path.insert(0, S + "/after")
import casadi as ca, numpy as np, config as c, control, model
N = c.NMPC; h, m = N["period"] / N["substeps"], N["substeps"]
f, _ = model.dynamics(True, N["friction_arm"], N["friction_pend"])
y, u, mu = ca.SX.sym("y", 4), ca.SX.sym("u"), ca.SX.sym("mu", 4); z = ca.vertcat(y, u)
k = f(y, u, 0); dk = ca.jacobian(k, z)
second, _ = ca.hessian(ca.dot(mu, k), z)
D = ca.Function("D", [y, u], [ca.densify(k), dk]).expand(); H2 = ca.Function("H2", [y, u, mu], [second]).expand()
x, lam = ca.SX.sym("x", 4), ca.SX.sym("lam", 4); a, b = (0, .5, .5, 1), (1 / 6, 1 / 3, 1 / 3, 1 / 6); eu = ca.SX(1, 5); eu[0, 4] = 1
X, Sx, tape = x, ca.horzcat(ca.SX.eye(4), ca.SX(4, 1)), []
for _ in range(m):
    ki, Ki, X1, S1, row = 0, 0, X, Sx, []
    for i in range(4):
        yi, Yi = (X, Sx) if i == 0 else (X + a[i] * h * ki, Sx + a[i] * h * Ki)
        ki, J = D(yi, u); Zi = ca.vertcat(Yi, eu); Ki = J @ Zi; row.append((yi, J, Zi)); X1 = X1 + b[i] * h * ki; S1 = S1 + b[i] * h * Ki
    tape.append(row); X, Sx = X1, S1
H, L = ca.SX(5, 5), lam
for row in reversed(tape):
    back, Ln = None, L
    for i in (3, 2, 1, 0):
        m_i = b[i] * h * L + (0 if back is None else a[i + 1] * h * back); yi, J, Zi = row[i]
        back = J[:, :4].T @ m_i; Ln = Ln + back; H = H + Zi.T @ H2(yi, u, m_i) @ Zi
    L = Ln
F = control._over_a_period(N["period"], m, N["friction_arm"], N["friction_pend"]); xm, um, lm = ca.MX.sym("x", 4), ca.MX.sym("u"), ca.MX.sym("l", 4); w = ca.vertcat(xm, um)
def theirs(v):
    e = F(v[:4], v[4]); return e
v = ca.MX.sym("v", 5)
fs = dict(hess_casadi=ca.Function("hess_casadi", [v, lm], [ca.triu(ca.densify(ca.hessian(ca.dot(lm, theirs(v)), v)[0]))]), jac_casadi=ca.Function("jac_casadi", [v], [ca.densify(ca.jacobian(theirs(v), v))]))
vs = ca.vertcat(x, u)
fs["hess_stagewise"] = ca.Function("hess_stagewise", [vs, lam], [ca.cse(ca.triu(ca.densify(H)))]); fs["jac_stagewise"] = ca.Function("jac_stagewise", [vs], [ca.cse(ca.densify(Sx))])
fs["both_stagewise"] = ca.Function("both_stagewise", [vs, lam], ca.cse([ca.triu(ca.densify(H)), ca.densify(Sx), X]))
jobs = []
for n, q in fs.items():
    g = ca.CodeGenerator(n + ".c"); g.add(q); g.generate(S + "/sens/"); jobs.append(subprocess.Popen(["gcc", "-O3", "-march=native", "-fPIC", "-shared", f"{S}/sens/{n}.c", "-o", f"{S}/sens/{n}.so", "-lm"]))
assert not any(j.wait() for j in jobs)
K = 2000; rng = np.random.default_rng(0); V = rng.uniform([[-1], [-4], [-10], [-20], [-.05]], [[1], [4], [10], [20], [.05]], (5, K)); LL = rng.normal(size=(4, K)); out = {}
for n, q in fs.items():
    g = ca.external(n, f"{S}/sens/{n}.so").map(K); args = (V, LL)[:q.n_in()]; g(*args); ts = []
    for _ in range(25): t = time.perf_counter(); r = g(*args); ts.append(time.perf_counter() - t)
    out[n] = np.asarray(r[0] if isinstance(r, (tuple, list)) else r); print(f"{n:15s} {q.n_instructions() if q.is_a('SXFunction') else 0:6d} instructions (0: calls), {1e6 * np.median(ts) / K:.2f} us a stage (least {1e6 * min(ts) / K:.2f})")
for q in ("hess", "jac"): print(q, "largest relative difference", f"{np.abs(out[q + '_casadi'] - out[q + '_stagewise']).max() / np.abs(out[q + '_casadi']).max():.0e}")
