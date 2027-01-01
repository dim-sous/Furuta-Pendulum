"""Perfect-model closed loop of f6cb4b1's NMPC: case, horizon, starting pendulum angle [deg]. argv: case horizon alpha0 [compile]"""
import sys, os, json, time, tempfile, numpy as np, casadi as ca
sys.path.insert(0, "../f6"); import config as c, control, model
case, H, a0 = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
A = dict(u_min=-.03, u_max=.04, rate=dict(on=True, min=-.01, max=.008)); r = .15/.129
s, more = {"N": (1., {}), "B": (1.3, {}), "A": (r, A | dict(control_horizon=.1)), "Afree": (r, A)}[case]
kw = dict(c.NMPC) | more | dict(horizon=H); kw["ipopt_warm"] = kw["ipopt_warm"] | dict(max_iter=300); T = kw["period"]
t0 = time.time(); plans = []; orig = ca.nlpsol
def patched(name, plugin, problem, opts=None):
    f = orig(name, plugin, problem, opts or {})
    if name not in ("cold", "warm"): return f
    class R:
        def __call__(self, **k): sol = f(**k); plans.append(np.asarray(sol["x"]).ravel()); return sol
        def stats(self): return f.stats()
    return R()
ca.nlpsol = patched
ctl = control.nmpc(**kw, dt=T, length=True)
if len(sys.argv) > 4: print("compiled", case, H, f"{time.time()-t0:.0f} s", flush=True); sys.exit()
f, P = model.dynamics(True, kw["friction_arm"], kw["friction_pend"], True); F = model.rk4_step(f, P, T, kw["substeps"], True)
x = np.array([0, np.deg2rad(a0), 0, 0]); X, U = [x], []
for k in range(300):
    u = ctl(k*T, np.r_[x, s])
    if not np.isfinite(u): break
    x = np.asarray(F(x, u, 0, s)[0]).ravel(); X.append(x); U.append(u)
X = np.array(X); n = round(H/T); away = lambda a: np.abs(np.rad2deg(a % (2*np.pi)) - 180)
d = away(X[:,1]); J = np.array([v[3] for v in ctl.solves]); it = np.array([v[2] for v in ctl.solves]); rise = J - np.minimum.accumulate(J)
end = away(np.array([p[4*n+1] for p in plans])); hit = np.flatnonzero(d <= 2); out = np.flatnonzero(d > 2)
res = dict(case=case, H=H, a0=a0, plan0=end[0], first=hit[0]*T if len(hit) else None, good=(out[-1]+1)*T if out[-1] < len(d)-1 else None,
    end=d[-1], arm=float(np.max(np.abs(np.rad2deg(X[:,0])))), J0=J[0], rise=rise.max()/J[0], it0=int(it[0]), it=int(it[1:].sum()), itmax=int(it[1:].max()),
    solves=len(J), fail=ctl.failures, wall=time.time()-t0)
np.savez(f"hz/{case}_{H}_{a0:g}.npz", X=X, U=U, J=J, it=it, end=end); json.dump(res, open(f"hz/{case}_{H}_{a0:g}.json", "w"), default=float)
print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in res.items()}, flush=True)
