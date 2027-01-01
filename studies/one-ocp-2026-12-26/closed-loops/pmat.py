import sys, pickle; which, root = sys.argv[1:3]; sys.path.insert(0, root)
import numpy as np, config as c
V = {"default": {}, "rates weighed": dict(q_arm_rate=.2, q_pendulum_rate=.3), "no weight on the arm": dict(q_arm=0.), "no weight on the change": dict(r_change=0.),
     "neither": dict(q_arm=0., r_change=0.), "constraint": dict(terminal=dict(weight=1., constraint=True)),
     "constraint, rate limits, uneven input limits": dict(terminal=dict(weight=1., constraint=True), rate=dict(on=True, min=-.004, max=.006), u_min=-.03, u_max=.045),
     "constraint, 10 ms, 2 substeps": dict(terminal=dict(weight=0., constraint=True), period=.01, substeps=2, horizon=.5)}
out = {}
for name, k in V.items():
    s = c.NMPC | k
    if which == "old":
        import control
        P, level = control._terminal(s["period"], s["substeps"], s["friction_arm"], s["friction_pend"], (s["q_arm"], s["q_pendulum"], s["q_arm_rate"], s["q_pendulum_rate"]), s["r"], s["r_change"], s["u_min"], s["u_max"], s["rate"], s["terminal"]["constraint"])
    else:
        import ocp
        pr = ocp.problem(**{key: v for key, v in s.items() if key not in ("solver", "options", "preview")})
        P, level = pr.P, (pr.g_high[pr.rows["terminal"]].item() if "terminal" in pr.rows else np.inf)
    out[name] = (P, level)
pickle.dump(out, open(f"P_{which}.pkl", "wb"))
