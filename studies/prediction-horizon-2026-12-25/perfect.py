"""The NMPC of f6cb4b1 against its own system model: zero model error, state feedback, no EKF."""
import sys, json, pickle, numpy as np, casadi as ca
sys.path.insert(0, sys.argv[1]); out, case = sys.argv[2], json.loads(sys.argv[3])
orig, log, lib = ca.nlpsol, [], {}
class Rec:
    def __init__(s, f, name): s.f, s.name = f, name
    def __call__(s, **kw):
        sol = s.f(**kw); st = s.f.stats()
        log.append(dict(solver=s.name, inputs={k: np.asarray(v).ravel().copy() for k, v in kw.items()}, status=st["return_status"],
                        it=st["iter_count"], ok=st["success"], **{k: np.asarray(sol[k]).ravel() for k in ("x","lam_g","lam_x","f","g")}))
        return sol
    def stats(s): return s.f.stats()
def patched(name, plugin, problem, opts=None):
    f = orig(name, plugin, problem, opts or {})
    if name in ("cold", "warm"):
        lib["path"], lib[name] = problem, opts; return Rec(f, name)
    return f
ca.nlpsol = patched
import config as c, control, model
s = case.pop("s", None); length = s is not None
kw = dict(c.NMPC); kw.update({k: v for k, v in case.items()})
kw["ipopt_warm"] = kw["ipopt_warm"] | dict(max_iter=300)
T = kw["period"]
ctl = control.nmpc(**kw, dt=T, length=length)
f, P = model.dynamics(True, kw["friction_arm"], kw["friction_pend"], length)
F = model.rk4_step(f, P, T, kw["substeps"], length)
x = np.zeros(4); X, U = [x], []
for k in range(300):
    u = ctl(k * T, np.r_[x, s] if length else x)
    if not np.isfinite(u): break
    x = np.asarray(F(x, u, 0, *([s] if length else []))[0]).ravel(); X.append(x); U.append(u)
X = np.array(X); dev = np.rad2deg((X[:, 1]) % (2*np.pi) - np.pi)
print(out, "failures:", ctl.failures, "| solves", len(log), "| pendulum from upright at end %.2f deg" % dev[-1])
print(" iterations:", [l["it"] for l in log])
pickle.dump(dict(library=lib, solves=log, X=X, U=U, T=T), open(out, "wb"))
