import sys, os, time
sys.path.insert(0, os.environ["ROOT"])
import numpy as np, casadi as ca, config as c, ocp
d = np.deg2rad; N = 50; soft = c.NMPC["soft"] | dict(on=True)
C = {"A": dict(q_arm_rate=.2, q_pendulum_rate=.3, u_min=-.0003),
     "B": dict(control_horizon=.1, rate=dict(on=True, min=-.01, max=.01), arm=dict(min=d(-5), max=d(9)), pendulum=dict(min=d(100), max=d(183)), soft=soft, u_min=-.01, u_max=.045, terminal=dict(weight=0., constraint=False)),
     "C": dict(arm=dict(min=d(-5), max=d(14)), pendulum=dict(min=d(100), max=d(186)), length=True, disturbance=True, push_tau=.05)}
name = sys.argv[1]; k = C[name]
settings = {key: v for key, v in (c.NMPC | dict(horizon=N * .005) | k).items() if key not in ("solver", "options", "preview")}
P = ocp.problem(**settings)
x = np.array([.1, d(165), -.5, 2.0]); refs = [0.5 - 2 * j * .005 for j in range(N + 1)]
p = P.pack(**dict(state=x, previous_input=0., references=refs) | (dict(length=1.1, disturbance=.004) if name == "C" else {}))
tight = c.NMPC["options"] | dict(ipopt=c.NMPC["options"]["ipopt"] | dict(tol=1e-10, bound_relax_factor=0.0))
best, _ = ocp.ipopt(P, tight)(p)
X = best[P.at["x"]]; U = best[P.at["u"]][:, 0]
low, high = P.bounds(p)
print(name, "at IPOPT's plan: inputs at a limit", int(np.sum(np.isclose(U, settings["u_min"], atol=1e-7) | np.isclose(U, settings["u_max"], atol=1e-7))), "of", len(U),
      "| angles at a hard limit", int(np.sum(np.isclose(best, low, atol=1e-7)[P.at["x"][1:, :2]] | np.isclose(best, high, atol=1e-7)[P.at["x"][1:, :2]])),
      "| slacks above 1e-6", int(np.sum(best[P.at["e"]] > 1e-6)) if P.at["e"].size else 0, "largest", best[P.at["e"]].max() if P.at["e"].size else 0,
      "| rate at a limit", int(np.sum(np.isclose(np.abs(U - X[:len(U), 4]), .01, atol=1e-7))) if settings["rate"]["on"] else "-", "| first input", U[0])
runs = [("hpipm 1e-10, m 1e-10", "hpipm", dict(inf=1e6, hpipm=dict(res_g_max=1e-10, res_b_max=1e-10, res_d_max=1e-10, res_m_max=1e-10))),
        ("hpipm 1e-10, m 1e-9", "hpipm", dict(inf=1e6, hpipm=dict(res_g_max=1e-10, res_b_max=1e-10, res_d_max=1e-10, res_m_max=1e-9))),
        ("hpipm 1e-9", "hpipm", dict(inf=1e6, hpipm=dict(res_g_max=1e-9, res_b_max=1e-9, res_d_max=1e-9, res_m_max=1e-9))),
        ("hpipm default", "hpipm", dict(inf=1e6)),
        ("osqp 1e-8", "osqp", dict(osqp=dict(verbose=False, eps_abs=1e-8, eps_rel=1e-8, max_iter=20000))),
        ("osqp 1e-9 polish", "osqp", dict(osqp=dict(verbose=False, eps_abs=1e-9, eps_rel=1e-9, max_iter=20000, polish=True))),
        ("qrqp", "qrqp", dict(print_iter=False, print_header=False)), ("proxqp", "proxqp", {}), ("daqp", "daqp", {}), ("highs", "highs", {}), ("qpoases", "qpoases", dict(printLevel="none"))]
for label, qp, qpo in runs:
    try:
        step = ocp.sqp_step(P, tight | dict(qp=qp, qp_options=qpo)); w = P.guess(p); t = time.perf_counter(); bad = []
        for i in range(40):
            w, s = step(w, p)
            if not s["success"]: bad.append((i, s["status"]))
        print(f"  {label:20s}: not solved at {bad[:3]}{'...' if len(bad) > 3 else ''} ({len(bad)}), u {np.abs(w - best)[P.at['u']].max():.1e}, x {np.abs(w - best)[P.at['x']].max():.1e}, e {np.abs(w - best)[P.at['e']].max() if P.at['e'].size else 0:.1e}, {1e3 * (time.perf_counter() - t) / 40:.1f} ms per step")
    except Exception as e:
        print(f"  {label:20s}: raised: {str(e).strip().splitlines()[-1][:200]}")
