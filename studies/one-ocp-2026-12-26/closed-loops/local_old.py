import sys, pickle; S = sys.argv[1]; sys.path.insert(0, S)
import numpy as np, casadi as ca
real, seen = ca.nlpsol, {}
class Proxy:
    def __init__(self, s): self.s = s
    def __call__(self, **k): seen["call"], seen["solver"] = k, self.s; seen["sol"] = self.s(**k); return seen["sol"]
    def __getattr__(self, name): return getattr(self.s, name)
def nlpsol(name, kind, problem, *a, **k):
    if isinstance(problem, dict): seen["nlp"] = problem
    return Proxy(real(name, kind, problem, *a, **k))
ca.nlpsol = nlpsol
import config as c, control
n, free = 100, 20
f = control.nmpc(**c.NMPC | dict(control_horizon=0.1), dt=c.DT)
u = f(0.0, np.zeros(4)); w = np.asarray(seen["sol"]["x"]).ravel(); st = seen["solver"].stats()
print("today's code, first OCP from hanging rest, control horizon 0.1 s:", st["return_status"], "iterations", st["iter_count"], "cost", float(seen["sol"]["f"]))
pickle.dump(dict(X=w[:4 * (n + 1)].reshape(n + 1, 4), U=w[4 * (n + 1):4 * (n + 1) + free], cost=float(seen["sol"]["f"])), open("local_old.pkl", "wb"))
new = pickle.load(open("local_new.pkl", "rb")); k = seen["call"]
fg = ca.Function("fg", [seen["nlp"]["x"], seen["nlp"]["p"]], [seen["nlp"]["f"], seen["nlp"]["g"]])
w2 = np.r_[new["X"].ravel(), new["U"]]
fv, gv = fg(w2, k["p"]); gv = np.asarray(gv).ravel()
viol = max(np.max(np.asarray(k["lbg"]).ravel() - gv), np.max(gv - np.asarray(k["ubg"]).ravel()), np.max(np.asarray(k["lbx"]).ravel() - w2), np.max(w2 - np.asarray(k["ubx"]).ravel()), 0.0)
print(f"the new plan put into today's OCP: cost {float(fv):.9f} (the new code gave {new['cost']:.9f}), largest constraint violation {viol:.1e}")
sol = seen["solver"](**k | dict(x0=w2)); st = seen["solver"].stats()
print(f"   today's IPOPT started from it: {st['return_status']} after {st['iter_count']} iterations at cost {float(sol['f']):.9f}, the inputs moved by at most {np.abs(np.asarray(sol['x']).ravel() - w2)[4 * (n + 1):].max():.1e} N m")
