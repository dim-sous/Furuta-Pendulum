"""The time of each function IPOPT calls on the OCP (default settings, 100 stages), compiled: least of 300 calls."""
import sys, time; which, root = sys.argv[1:3]; sys.path.insert(0, root)
import numpy as np, casadi as ca
seen = {}; real = ca.nlpsol
def nlpsol(name, kind, problem, *a, **k):
    if isinstance(problem, dict): seen["nlp"] = problem
    return real(name, kind, problem, *a, **k)
ca.nlpsol = nlpsol
import config as c, control
f = control.nmpc(**c.NMPC, dt=c.DT); ca.nlpsol = real
nlp = seen["nlp"]; solver = ca.nlpsol("nlp", "ipopt", nlp)
mod = __import__("ocp") if which == "new" else control
names = list(solver.get_function()); lib = mod._compiled([solver.oracle(), *(solver.get_function(n) for n in names)])
rng = np.random.default_rng(0); total = 0
print(which, "unknowns", nlp["x"].numel(), "constraints", nlp["g"].numel(), "parameters", nlp["p"].numel())
for n in names:
    g = ca.external(n, lib); args = [rng.normal(size=g.size_in(i)) * 0.1 for i in range(g.n_in())]
    ts = []
    for _ in range(300):
        t = time.perf_counter(); g(*args); ts.append(time.perf_counter() - t)
    out = g(*args); nnz = sum(o.nnz() for o in (out if isinstance(out, (list, tuple)) else [out]))
    print(f"   {n:14s} least {1e3 * min(ts):.3f} ms, median {1e3 * np.median(ts):.3f} ms, nonzeros out {nnz}")
