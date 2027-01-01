"""A whole bench run of commit f6cb4b1 with one way of making the warm solves; saves every solve's outcome."""
import sys, pickle, json, time
import numpy as np
import casadi as ca
import os
here = os.path.dirname(os.path.abspath(sys.argv[0]))
sys.path.insert(0, os.path.abspath(here + "/../f6"))
out, settings, strategy = sys.argv[1], json.loads(sys.argv[2]), sys.argv[3]
N = 100; M = 4 * (N + 1)
orig, shared = ca.nlpsol, dict(prev_p=None, log=[])

class Cold:
    def __init__(self, f): self.f = f
    def __call__(self, **kw):
        sol = self.f(**kw); st = self.f.stats(); shared["prev_p"] = np.asarray(kw["p"]).ravel().copy()
        shared["log"].append(dict(rounds=st["iter_count"], subs=1, status=st["return_status"], note="first", f=float(sol["f"])))
        return sol
    def stats(self): return self.f.stats()

class Warm:
    def __init__(self, lib, cold, warm):
        mk = lambda o: orig("s", "ipopt", lib, {"print_time": False, "ipopt": o})
        self.warm, self.sub = mk(warm | dict(max_iter=300)), mk(warm | dict(max_iter=100))
        self.cold, self.fresh = mk(cold), mk(cold | dict(max_iter=1000))
        self.nlp = ca.external("nlp", lib)
    def g(self, w, p): return np.asarray(self.nlp(w, p)[1]).ravel()
    def one(self, s, guess, p, b):
        sol = s(**guess, p=p, **b); st = s.stats()
        return sol, st["success"], st["iter_count"], st["return_status"]
    def __call__(self, x0, lam_g0, lam_x0, p, **b):
        x0, p = np.asarray(x0).ravel(), np.asarray(p).ravel()
        guess, note, subs = dict(x0=x0, lam_g0=lam_g0, lam_x0=lam_x0), "", 1
        if strategy in ("base", "ref"):
            sol, ok, rounds, status = self.one(self.warm, guess, p, b)
            if not ok and strategy == "ref":
                sol, ok, r2, status = self.one(self.cold, dict(x0=x0), p, b); rounds += r2; subs = 2; note = "fresh settings after a failure"
        elif strategy == "fresh":
            sol, ok, rounds, status = self.one(self.fresh, dict(x0=x0), p, b)
        elif strategy == "tail":
            X = x0[:M].reshape(N + 1, 4).copy(); X[-1] -= self.g(x0, p)[4:M].reshape(N, 4)[-1]
            sol, ok, rounds, status = self.one(self.warm, guess | dict(x0=np.r_[X.ravel(), x0[M:]]), p, b)
        elif strategy == "sim":
            X = np.zeros((N + 1, 4)); X[0] = p[:4]
            for k in range(N):
                X[k + 1] = -self.g(np.r_[X.ravel(), x0[M:]], p)[4:M].reshape(N, 4)[k]
            sol, ok, rounds, status = self.one(self.warm, guess | dict(x0=np.r_[X.ravel(), x0[M:]]), p, b)
        elif strategy == "cont":
            p0 = p.copy(); p0[:4] = x0[:4]
            if len(p) > 5: p0[5] = shared["prev_p"][5]
            tau, step, rounds, subs, ok = 0.0, 1.0, 0, 0, True
            while tau < 1:
                t = min(1.0, tau + step)
                sol, good, r, status = self.one(self.sub, guess, p0 + t * (p - p0), b); rounds += r; subs += 1
                if good:
                    tau, step = t, min(1.0, 2 * step)
                    guess = dict(x0=sol["x"], lam_g0=sol["lam_g"], lam_x0=sol["lam_x"])
                else:
                    step /= 2
                    if step < 2.0**-12: ok = False; break
            note = f"smallest step {step:.2g}" if subs > 1 else ""
        if not ok: pickle.dump(dict(x0=x0, lam_g0=np.asarray(lam_g0).ravel(), lam_x0=np.asarray(lam_x0).ravel(), p=p, prev_p=shared["prev_p"], b={k: np.asarray(v).ravel() for k, v in b.items()}), open(out.replace(".pkl", ".stuck"), "wb"))
        self._stats = dict(success=bool(ok), return_status=status, iter_count=rounds)
        shared["prev_p"] = p.copy()
        shared["log"].append(dict(rounds=rounds, subs=subs, status=status, note=note, f=float(sol["f"])))
        return sol
    def stats(self): return self._stats

def patched(name, plugin, problem, opts=None):
    if name == "cold":
        shared["cold"] = opts["ipopt"]; return Cold(orig(name, plugin, problem, opts))
    if name == "warm":
        return Warm(problem, shared["cold"], opts["ipopt"])
    return orig(name, plugin, problem, opts or {})
ca.nlpsol = patched
import bench, config
assert "/f6/" in bench.__file__ and "max_pendulum_error" in config.NMPC, bench.__file__
bench.stamp = lambda took: None
bench.Record = lambda **kw: type("R", (), kw)
began = time.time()
rec = bench.run(bench.Config(**settings))
log = shared["log"]
pickle.dump(dict(settings=settings, strategy=strategy, log=log, t=rec.t, x=rec.x, u=rec.u, failed=rec.failed_checks,
                 wall=time.time() - began, solve_time=getattr(rec, "solve_time", None)), open(out, "wb"))
print(out, "done:", rec.failed_checks, f"{time.time()-began:.0f} s")
