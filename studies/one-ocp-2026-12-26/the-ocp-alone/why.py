"""Test C: where does the repeated SQP step go, against IPOPT's plan?"""
import sys, os
sys.path.insert(0, os.environ["ROOT"])
import numpy as np, config as c, ocp
d = np.deg2rad; N = 50
which = sys.argv[1]
k = dict(arm=dict(min=d(-5), max=d(14)), pendulum=dict(min=d(100), max=d(186)), terminal=dict(weight=1., constraint=True), length=True, disturbance=True, push_tau=.05)
if which == "noset": k["terminal"] = dict(weight=1., constraint=False)
if which == "nolimits": k |= dict(arm=c.NMPC["arm"], pendulum=c.NMPC["pendulum"])
if which == "noextra": k |= dict(length=False, disturbance=False); k.pop("push_tau")
settings = {key: v for key, v in (c.NMPC | dict(horizon=N * .005) | k).items() if key not in ("solver", "options", "preview")}
problem = ocp.problem(**settings)
options = c.NMPC["options"] | dict(ipopt=c.NMPC["options"]["ipopt"] | dict(tol=1e-10, bound_relax_factor=0.0))
x = np.array([.1, d(165), -.5, 2.0]); refs = [0.5 - 2 * j * .005 for j in range(N + 1)]
v = dict(state=x, previous_input=0., references=refs) | (dict(length=1.1) if k.get("length") else {}) | (dict(disturbance=.004) if k.get("disturbance") else {})
p = problem.pack(**v); best, s = ocp.ipopt(problem, options)(p); step = ocp.sqp_step(problem, options)
import casadi as ca
G = ca.Function("G", [problem.w, problem.p], [problem.g])
def viol(w):
    g = np.asarray(G(w, p)).ravel(); lo, hi = problem.bounds(p)
    return max(np.max(problem.g_low - g), np.max(g - problem.g_high), np.max(lo - w), np.max(w - hi), 0)
print(which, "IPOPT:", s, "cost", problem.value(best, p), "violation", viol(best), "level row", problem.rows.get("terminal"))
if "terminal" in problem.rows:
    g = np.asarray(G(best, p)).ravel(); print("  V_f at IPOPT's plan", g[problem.rows["terminal"]].ravel(), "level c", problem.g_high[problem.rows["terminal"]].ravel())
w = problem.guess(p)
for i in range(60):
    new, s = step(w, p); move = np.abs(new - w).max(); w = new
    if i < 12 or i % 8 == 0 or i == 59:
        g = np.asarray(G(w, p)).ravel()
        print(f"  {i:2d} step {move:.2e} cost {problem.value(w, p):.6f} violation {viol(w):.1e} apart from IPOPT {np.abs(w - best).max():.2e} QP its {s['iterations']} {s['status']}" + (f" V_f {g[problem.rows['terminal']].ravel()[0]:.4f}" if "terminal" in problem.rows else ""))
# from IPOPT's plan: is it a fixed point of the step?
new, s = step(best, p); print("  from IPOPT's plan: step", np.abs(new - best).max(), s["status"])
w = best + 1e-3 * np.random.default_rng(0).standard_normal(best.size)
for i in range(30): w, s = step(w, p)
print("  from IPOPT's plan moved by 1e-3, 30 steps: apart", np.abs(w - best).max(), s["status"])
