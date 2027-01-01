"""Closed loop with RTI on the new code, the true state. At each sampling instant the QP that HPIPM solved is solved
again by qpOASES, an active-set method, from the same plan: how far is HPIPM's step from the exact one?
usage: exact.py out key=value ..."""
import sys, json, pickle; sys.path.insert(0, "/home/dsous/code/learning/toys/Furuta Pendulum")
import numpy as np, bench, ocp; bench.stamp = lambda s: None
more = {k: json.loads(v) if v[0] in "0123456789.-" or v in ("true", "false") else v for k, v in (w.split("=") for w in sys.argv[2:])}
tol = more.pop("tol", None)
log, original = [], ocp.sqp_step
def both(problem, options):
    if tol:
        options = options | dict(qp_options=options["qp_options"] | dict(hpipm=dict(res_g_max=tol, res_b_max=tol, res_d_max=tol, res_m_max=tol)))
    fast, exact = original(problem, options), original(problem, options | dict(qp="qpoases", qp_options=dict(printLevel="none")))
    u = problem.at["u"]
    def step(w, p):
        a, sa = fast(w, p); b, sb = exact(w, p)
        log.append((abs(a - b)[u[0, 0]], np.abs(a - b)[u].max(), sa["qp_iterations"], sa["success"], sb["success"], a[u[0, 0]], b[u[0, 0]]))
        return a, sa
    return step
ocp.sqp_step = both
r = bench.run(bench.Config(**dict(controller="NMPC", sees="truth", nmpc_solver="RTI") | more))
L = np.array(log, dtype=float)
pickle.dump(dict(log=L, t=r.t, u=r.u, x=r.x, failed=list(r.failed_checks)), open(sys.argv[1], "wb"))
first, plan = L[:, 0], L[:, 1]
print(f"{' '.join(sys.argv[2:]):70s} {len(L)} QPs, qpOASES solved {int(L[:, 4].sum())}, HPIPM {int(L[:, 3].sum())} | first input apart from the exact one: median {np.median(first):.1e}, 99th percentile {np.percentile(first, 99):.1e}, largest {first.max():.1e} N m; over 1e-6 in {int((first > 1e-6).sum())}, over 1e-4 in {int((first > 1e-4).sum())}, over 1e-3 in {int((first > 1e-3).sum())} | whole plan: largest {plan.max():.1e} N m | failed {r.failed_checks}")
k = int(np.argmax(first)); print(f"   the worst: OCP {k + 1} at t = {0.005 * (k + 1):.3f} s: HPIPM {1e3 * L[k, 5]:.4f} mN m, exact {1e3 * L[k, 6]:.4f} mN m, {int(L[k, 2])} HPIPM iterations")
