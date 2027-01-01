"""Run one bench case of commit f6cb4b1 and save every NMPC solve: its inputs, IPOPT's status and its solution."""
import sys, pickle, json
import numpy as np
import casadi as ca
sys.path.insert(0, sys.argv[1])
out, settings = sys.argv[2], json.loads(sys.argv[3])
orig, log, lib = ca.nlpsol, [], {}

class Rec:
    def __init__(self, f, name): self.f, self.name = f, name
    def __call__(self, **kw):
        sol = self.f(**kw)
        st = self.f.stats()
        log.append(dict(solver=self.name, inputs={k: np.asarray(v).ravel().copy() for k, v in kw.items()},
                        status=st["return_status"], iterations=st["iter_count"], success=st["success"],
                        **{k: np.asarray(sol[k]).ravel() for k in ("x", "lam_g", "lam_x", "f", "g")}))
        return sol
    def stats(self): return self.f.stats()

def patched(name, plugin, problem, opts=None):
    f = orig(name, plugin, problem, opts or {})
    if name in ("cold", "warm"):
        lib["path"], lib[name] = problem, opts
        return Rec(f, name)
    return f
ca.nlpsol = patched
import bench
cfg = bench.Config(**settings)
bench.stamp = lambda took: None
bench.Record = lambda **kw: type("R", (), kw)
rec = bench.run(cfg)
print("failed checks:", rec.failed_checks)
print("solves:", len(log), "last:", log[-1]["status"], log[-1]["iterations"])
it = [s["iterations"] for s in log]
print("iterations per solve:", it)
pickle.dump(dict(settings=settings, library=lib, solves=log, t=rec.t, x=rec.x, u=rec.u), open(out, "wb"))
