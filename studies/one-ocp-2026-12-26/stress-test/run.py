"""One closed-loop simulation of the stress test, with the project's code, the EKF's estimate, every other setting at its
default. usage: run.py case-index solver repeat [key=value ...]  ->  out/<index>-<solver>-<repeat>.pkl"""
import sys, gc, json, pickle, re; sys.path.insert(0, "/home/dsous/code/learning/toys/Furuta Pendulum")
import numpy as np, bench, ocp, config as c, cases as K; bench.stamp = lambda s: None
index, solver, repeat = int(sys.argv[1]), sys.argv[2], int(sys.argv[3])
extra = {k: json.loads(v) if v[0] in "0123456789.-" or v in ("true", "false") else v for k, v in (w.split("=") for w in sys.argv[4:])}
tol = extra.pop("tol", None); tag = extra.pop("tag", ""); inf = extra.pop("inf", None)
C = K.cases(c.PLANT["l_pend"]); name = list(C)[index]; settings, shape = C[name]
k = dict(controller="NMPC", sees="EKF", nmpc_solver=solver) | settings | extra
if repeat: k["alpha0"] = k.get("alpha0", float(np.rad2deg(c.RUN["x0"][1]))) + float(np.rad2deg(1e-6 * repeat))
if shape: bench._reference = lambda cfg: K.reference(shape)
qp, original = [], ocp.sqp_step
def logged(problem, options):
    if tol: options = options | dict(hpipm=options["hpipm"] | dict(hpipm=dict(res_g_max=tol, res_b_max=tol, res_d_max=tol, res_m_max=tol)))
    if inf: options = options | dict(hpipm=options["hpipm"] | dict(inf=inf))
    step = original(problem, options)
    def f(w, p):
        w, s = step(w, p); qp.append(s["qp_iterations"]); return w, s
    return f
ocp.sqp_step = logged
cfg = bench.Config(**k); ref = bench._reference(cfg); gc.collect(); gc.freeze(); gc.disable(); r = bench.run(cfg)
n = len(r.u); t, x, u = r.t[:n], r.x[:n], r.u; hold = round(c.NMPC["period"] / c.DT); at = np.arange(0, n, hold)
th_ref = np.array([ref(s) for s in t]); N = c.NMPC
err = (x[:, 0] - th_ref + np.pi) % (2 * np.pi) - np.pi; up = np.abs((x[:, 1] % (2 * np.pi)) - np.pi)
J = N["period"] * np.sum(N["q_pendulum"] * 2 * (1 + np.cos(x[at, 1])) + N["q_arm"] * 2 * (1 - np.cos(x[at, 0] - th_ref[at])) + N["r"] * u[at]**2 + N["r_change"] * np.diff(np.r_[0, u[at]])**2) if n else np.nan
lim = dict(arm=(cfg.nmpc_theta_min, cfg.nmpc_theta_max), pendulum=(cfg.nmpc_alpha_min, cfg.nmpc_alpha_max))
passed = {j: (float(max(0, np.max(np.maximum((-np.inf if lo is None else lo) - np.rad2deg(x[:, i]), np.rad2deg(x[:, i]) - (np.inf if hi is None else hi))))) if n else np.nan) for i, (j, (lo, hi)) in enumerate(lim.items()) if lo is not None or hi is not None}
stop = next((float(re.search(r"t = ([0-9.]+) s", m).group(1)) for m in r.failed_checks if "did not converge" in m or "blew up" in m), None)
late = t >= max(K.T0, 2.0)
out = dict(name=name, solver=solver, repeat=repeat, tag=tag, J=float(J), n=n, duration=cfg.duration, stop=stop, failed=list(r.failed_checks),
           stands=bool(n and stop is None and np.rad2deg(up[t >= cfg.duration - 0.5]).max() < 2.0), up_end=float(np.rad2deg(up[-1])) if n else np.nan,
           arm_rms=float(np.rad2deg(np.sqrt(np.mean(err[late]**2)))) if late.any() else np.nan, arm_max=float(np.rad2deg(np.abs(err[late]).max())) if late.any() else np.nan,
           passed=passed, u_passed=float(max(0, np.max(np.maximum(cfg.nmpc_u_min - u, u - cfg.nmpc_u_max)))) if n else np.nan,
           rate_passed=float(max(0, np.max(np.maximum(cfg.nmpc_rate_min - np.diff(np.r_[0, u[at]]), np.diff(np.r_[0, u[at]]) - cfg.nmpc_rate_max)))) if n and cfg.nmpc_rate else 0.0,
           wall=1e3 * np.asarray(r.solve_time) if n else np.array([]), it=np.asarray(r.solve_iterations) if n else np.array([]), qp=np.array(qp), first_upright=r.numbers.get("first_upright"), numbers=dict(r.numbers),
           t=t[::hold], x=x[::hold], u=u[::hold], ref=th_ref[::hold])
pickle.dump(out, open(f"out/{index:02d}-{solver}-{repeat}{tag}.pkl", "wb"))
w = out["wall"][1:]; print(f"{index:02d} {solver:5s} {repeat} {name[:52]:52s} J {J:9.3f} stands {out['stands']} stop {stop} arm rms {out['arm_rms']:.2f} max {out['arm_max']:.1f} passed {passed} OCP mean {w.mean() if len(w) else np.nan:.2f} max {w.max() if len(w) else np.nan:.1f} ms; qp its mean {np.mean(qp) if qp else np.nan:.1f} max {max(qp) if qp else 0}; {str(r.failed_checks)[:120]}")
