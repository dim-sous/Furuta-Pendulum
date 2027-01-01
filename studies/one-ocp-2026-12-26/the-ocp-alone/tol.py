import sys, os
sys.path.insert(0, os.environ["ROOT"])
import numpy as np, casadi as ca, config as c, ocp
qp = dict(h=ca.Sparsity.diag(2), a=ca.Sparsity.dense(1, 2))
ok = []
for key in ("mu0", "alpha_min", "res_g_max", "res_b_max", "res_d_max", "res_m_max", "iter_max", "stat_max", "pred_corr", "reg_prim", "lam_min", "t_min", "tol_stat", "tol_comp", "mode", "warm_start"):
    try:
        ca.conic("s", "hpipm", qp, dict(N=1, nx=[1, 1], nu=[0, 0], ng=[0, 0], hpipm={key: 1e-10 if "max" in key and key not in ("iter_max", "stat_max") else 1})); ok.append(key)
    except Exception as e:
        pass
print("HPIPM options CasADi takes:", ok)
d = np.deg2rad; N = 50; soft = c.NMPC["soft"] | dict(on=True)
k = dict(control_horizon=.1, rate=dict(on=True, min=-.01, max=.01), arm=dict(min=d(-5), max=d(9)), pendulum=dict(min=d(100), max=d(183)), soft=soft, u_min=-.01, u_max=.045, terminal=dict(weight=0., constraint=False))
settings = {key: v for key, v in (c.NMPC | dict(horizon=N * .005) | k).items() if key not in ("solver", "options", "preview")}
P = ocp.problem(**settings)
x = np.array([.1, d(165), -.5, 2.0]); refs = [0.5 - 2 * j * .005 for j in range(N + 1)]
p = P.pack(state=x, previous_input=0., references=refs)
tight = c.NMPC["options"] | dict(ipopt=c.NMPC["options"]["ipopt"] | dict(tol=1e-10, bound_relax_factor=0.0))
best, _ = ocp.ipopt(P, tight)(p); loose_best, _ = ocp.ipopt(P, c.NMPC["options"])(p)
print("IPOPT default against tight: u", np.abs(best - loose_best)[P.at["u"]].max(), "x", np.abs(best - loose_best)[P.at["x"]].max())
import time
for name, qpo in (("hpipm default", dict(inf=1e6)), ("hpipm tight", dict(inf=1e6, hpipm=dict(res_g_max=1e-10, res_b_max=1e-10, res_d_max=1e-10, res_m_max=1e-10))),
                  ("osqp quiet", dict(osqp=dict(verbose=False, eps_abs=1e-8, eps_rel=1e-8, max_iter=20000)))):
    for start in ("default", "tight"):
        opts = (tight if start == "tight" else c.NMPC["options"]) | dict(qp=name.split()[0], qp_options=qpo)
        ref = best if start == "tight" else loose_best
        try:
            step = ocp.sqp_step(P, opts); w = P.guess(p); t = time.perf_counter(); n_ok = 0
            for _ in range(40):
                w, s = step(w, p); n_ok += s["success"]
            print(f"{name:14s} against IPOPT {start:7s}: QPs solved {n_ok}/40, u {np.abs(w - ref)[P.at['u']].max():.1e}, first u {abs(w - ref)[P.at['u'][0, 0]]:.1e}, x {np.abs(w - ref)[P.at['x']].max():.1e}, e {np.abs(w - ref)[P.at['e']].max():.1e}, {1e3 * (time.perf_counter() - t) / 40:.1f} ms per step; {s['status']}")
        except Exception as e:
            print(name, "failed:", str(e)[-300:])
