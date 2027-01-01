"""One case: today's code (argv[1] = old) or the new one. First OCP by IPOPT through control.nmpc; with the new code also
the SQP step repeated on that OCP, against IPOPT's plan."""
import sys, os, pickle
which, case = sys.argv[1], int(sys.argv[2])
sys.path.insert(0, os.environ["NOW"] if which == "old" else os.environ["ROOT"])
import numpy as np, config as c, control
d = np.deg2rad; N = 50; soft = c.NMPC["soft"] | dict(on=True)
tight = dict(tol=1e-10, bound_relax_factor=0.0)
base = c.NMPC | dict(horizon=N * .005, dt=c.DT, preview=True, reference=lambda t: 0.5 - 2 * t)
base |= dict(ipopt=c.NMPC["ipopt"] | tight) if which == "old" else dict(options=c.NMPC["options"] | dict(ipopt=c.NMPC["options"]["ipopt"] | tight))
C = {"nothing on": {}, "beta 0, rates weighed": dict(terminal=dict(weight=0., constraint=False), q_arm_rate=.2, q_pendulum_rate=.3),
     "rate": dict(rate=dict(on=True, min=-.01, max=.01)), "hard angles": dict(arm=dict(min=d(-5), max=d(14)), pendulum=dict(min=d(100), max=d(186))),
     "soft arm": dict(arm=dict(min=d(-5), max=d(9)), soft=soft),
     "soft both, rate, input": dict(arm=dict(min=d(-5), max=d(9)), pendulum=dict(min=d(100), max=d(183)), soft=soft, rate=dict(on=True, min=-.02, max=.02), u_min=-.01, u_max=.045),
     "control horizon": dict(control_horizon=.1), "control horizon, rate, soft": dict(control_horizon=.1, rate=dict(on=True, min=-.01, max=.01), arm=dict(min=d(-5), max=d(9)), soft=soft),
     "terminal set": dict(terminal=dict(weight=1., constraint=True)), "length": dict(length=True), "disturbance": dict(disturbance=True, push_tau=.05),
     "test A": dict(q_arm_rate=.2, q_pendulum_rate=.3, u_min=-.0003),
     "test B": dict(control_horizon=.1, rate=dict(on=True, min=-.01, max=.01), arm=dict(min=d(-5), max=d(9)), pendulum=dict(min=d(100), max=d(183)), soft=soft, u_min=-.01, u_max=.045, terminal=dict(weight=0., constraint=False)),
     "test C": dict(arm=dict(min=d(-5), max=d(14)), pendulum=dict(min=d(100), max=d(186)), terminal=dict(weight=1., constraint=True), length=True, disturbance=True, push_tau=.05),
     "beta 3": dict(terminal=dict(weight=3., constraint=False)), "q_arm 0, r_change 0": dict(q_arm=0., r_change=0.)}
name = list(C)[case]; k = C[name]
x = np.array([.1, d(165), -.5, 2.0]); X = np.r_[x, [.004] if k.get("disturbance") else [], [1.1] if k.get("length") else []]
f = control.nmpc(**base | k); u = f(0., X); t, took, it, cost = f.solves[0]
out = dict(u=u, cost=cost, it=it, failed=bool(f.failures))
if which == "new" and not f.failures:
    import ocp
    settings = {key: v for key, v in (base | k).items() if key not in ("solver", "options", "preview", "dt", "reference")}
    problem = ocp.problem(**settings); options = base["options"]
    refs = [base["reference"](j * .005) for j in range(N + 1)]
    v = dict(state=x, previous_input=0., references=refs) | (dict(length=1.1) if k.get("length") else {}) | (dict(disturbance=.004) if k.get("disturbance") else {})
    p = problem.pack(**v); best, _ = ocp.ipopt(problem, options)(p); step = ocp.sqp_step(problem, options)
    w, ok, its = problem.guess(p), 0, []
    for _ in range(40):
        w, s = step(w, p); ok += s["success"]; its.append(s["iterations"])
    gap = {kind: np.abs(w - best)[where].max() if where.size else 0. for kind, where in problem.at.items()}
    out |= dict(gap=gap, ok=ok, its=max(its), said=s["status"], u_star=best[problem.at["u"][0, 0]], n=len(w), m=len(problem.g_low))
pickle.dump(out, open(f"{which}{case}.pkl", "wb"))
if which == "new":
    a = pickle.load(open(f"old{case}.pkl", "rb"))
    print(f"{name:28s} IPOPT old/new: input apart {abs(a['u'] - out['u']):.1e} N m, cost {abs(a['cost'] - out['cost']):.1e} of {a['cost']:.4f}, iterations {a['it']}/{out['it']}, failed {a['failed']}/{out['failed']}" +
          ("" if out["failed"] else f" | SQP x40: QPs solved {out['ok']}/40, up to {out['its']} iterations, apart from IPOPT: x {out['gap']['x']:.1e}, u {out['gap']['u']:.1e}, e {out['gap']['e']:.1e}; {out['said']}"))
