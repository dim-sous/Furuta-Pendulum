"""One closed loop with the project's code in `root`. usage: run.py root solver case repeat out [key=value ...]"""
import sys, gc, json, pickle, time; root, solver, case, repeat, out = sys.argv[1:6]; sys.path.insert(0, root)
import numpy as np, bench, config as c; bench.stamp = lambda s: None
CASES = dict(swing=dict(duration=10.0), step=dict(duration=10.0, theta_ref=45.0, theta_ref_time=5.0), tap=dict(duration=7.0, tap_size=0.02, tap_time=5.0, tap_length=0.02), tap40=dict(duration=7.0, tap_size=0.04, tap_time=5.0, tap_length=0.02), long=dict(duration=5.0, l_pend=1.3 * c.PLANT["l_pend"]))
CASES |= {f"from{a}": dict(duration=4.0, alpha0=float(a)) for a in (90, 120, 150, 170)}
more = {k: json.loads(v) if v[0] in "0123456789.-" or v in ("true", "false") else v for k, v in (w.split("=") for w in sys.argv[6:])}; k = dict(controller="NMPC", sees="EKF") | CASES[case] | more
if solver != "-": k["nmpc_solver"] = solver
if case[:4] != "from": k["alpha0"] = float(np.rad2deg(c.RUN["x0"][1] + 1e-6 * int(repeat)))
cfg = bench.Config(**k); gc.collect(); gc.freeze(); gc.disable(); r = bench.run(cfg)
n = len(r.u); at = np.arange(0, n, 5); ref = np.array([bench._reference(cfg)(t) for t in r.t[at]]); u, x = r.u[at], r.x[at]; C = c.NMPC
J = C["period"] * np.cumsum(C["q_pendulum"] * 2 * (1 + np.cos(x[:, 1])) + C["q_arm"] * 2 * (1 - np.cos(x[:, 0] - ref)) + C["r"] * u**2 + C["r_change"] * np.diff(np.r_[0, u])**2)
pickle.dump(dict(version=solver, case=case, repeat=int(repeat), J=J, at=r.t[at], t=r.t, x=r.x, u=r.u, wall=1e3 * r.solve_time, more=np.zeros((len(r.solve_time), 3)), it=r.solve_iterations, cost=r.solve_cost, numbers=dict(r.numbers), failed=r.failed_checks), open(out, "wb"))
w = 1e3 * r.solve_time[1:]; print(f"{solver:6s}{case:8s}{repeat} J {J[-1]:.3f}, for good {r.numbers.get('upright_for_good', np.nan):.3f} s, arm {r.numbers['arm_swing']:.1f} deg; OCP mean {w.mean():.2f} largest {w.max():.1f} ms, over 5: {100 * np.mean(w > 5):.1f} %; {str(r.failed_checks)[:200]}")
