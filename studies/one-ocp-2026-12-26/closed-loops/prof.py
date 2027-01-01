"""Where the time of one SQP step goes: the QP's matrices, the QP solver, the rest. Median of 300 calls at one plan."""
import sys, time; which, root = sys.argv[1:3]; sys.path.insert(0, root)
import numpy as np, casadi as ca
made = {}; real_conic, real_ext = ca.conic, ca.external
def conic(*a, **k): made["conic"] = real_conic(*a, **k); return made["conic"]
def external(*a, **k):
    f = real_ext(*a, **k); made.setdefault("ext", []).append(f); return f
ca.conic, ca.external = conic, external
import config as c, control
x0 = np.array([0.1, np.deg2rad(165), -0.5, 2.0])
f = control.nmpc(**c.NMPC | dict(solver="RTI"), dt=c.DT)
hold = 5; us = [f(k * c.DT, x0) for k in range(hold * 3)]          # first OCP by IPOPT, then two SQP steps
lin = [g for g in made["ext"] if g.name() == "qp"][0]; hp = made["conic"]
def med(fn, n=300):
    ts = []
    for _ in range(n):
        t = time.perf_counter(); fn(); ts.append(time.perf_counter() - t)
    return 1e3 * np.median(ts), 1e3 * np.min(ts)
if which == "new":
    import ocp
    P = ocp.problem(**{k: v for k, v in c.NMPC.items() if k not in ("solver", "options", "preview")})
    p = P.pack(state=x0, previous_input=us[-1], references=np.zeros(P.n + 1)); w = P.guess(p)
    step = ocp.sqp_step(P, c.NMPC["options"])
    for _ in range(5): w, s = step(w, p)
    h, g, a, gg = lin(w, p); low, high = P.bounds(p); gv = np.asarray(gg).ravel()
    print("new: one whole step %.3f ms (least %.3f)" % med(lambda: step(w, p)))
    print("     the QP's matrices %.3f ms (least %.3f)" % med(lambda: lin(w, p)))
    print("     the QP solver %.3f ms (least %.3f)" % med(lambda: hp(h=h, g=g, a=a, lba=P.g_low - gv, uba=P.g_high - gv, lbx=low - w, ubx=high - w)), "| iterations", hp.stats()["iter_count"])
    print("     the limits %.4f ms" % med(lambda: P.bounds(p))[0], "| nnz of H", h.nnz(), "of A", a.nnz(), "| unknowns", w.size, "rows", gv.size)
else:
    n = 100; m = 4 * (n + 1)
    w = np.r_[np.linspace(x0, [0, np.pi, 0, 0], n + 1).ravel(), np.zeros(n)]
    model = c.NMPC["period"], c.NMPC["substeps"], c.NMPC["friction_arm"], c.NMPC["friction_pend"]
    weights = (c.NMPC["q_arm"], c.NMPC["q_pendulum"], c.NMPC["q_arm_rate"], c.NMPC["q_pendulum_rate"])
    Pm, _ = control._terminal(*model, weights, c.NMPC["r"], c.NMPC["r_change"], c.NMPC["u_min"], c.NMPC["u_max"], c.NMPC["rate"], False)
    p = np.r_[x0, us[-1], np.zeros(n + 1), 1.0, Pm.ravel()]
    it = control._one_iteration(control._over_a_period(*model), n, c.NMPC["period"], weights, c.NMPC["r"], c.NMPC["r_change"], c.NMPC["u_min"], c.NMPC["u_max"], True)
    lin = [g for g in made["ext"] if g.name() == "qp"][-1]; hp = made["conic"]
    for _ in range(5): w, s = it(w, p)
    h, g, a, b = lin(w, p)
    low, high = np.full(6 * n + 5, -np.inf), np.full(6 * n + 5, np.inf); low[:5] = high[:5] = 0.0; low[5::6], high[5::6] = c.NMPC["u_min"] - w[m:], c.NMPC["u_max"] - w[m:]
    print("today: one whole step %.3f ms (least %.3f)" % med(lambda: it(w, p)))
    print("     the QP's matrices %.3f ms (least %.3f)" % med(lambda: lin(w, p)))
    print("     the QP solver %.3f ms (least %.3f)" % med(lambda: hp(h=h, g=g, a=a, lba=b, uba=b, lbx=low, ubx=high)), "| iterations", hp.stats()["iter_count"])
    print("     nnz of H", h.nnz(), "of A", a.nnz(), "| unknowns", 6 * n + 5, "rows", np.asarray(b).size)
