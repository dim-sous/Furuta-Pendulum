"""Where the time of the RTI's OCPs goes in a closed loop (swing-up, EKF, 6 s): the QP's matrices, the QP solver, the rest."""
import sys, time, gc; root = sys.argv[1]; sys.path.insert(0, root)
import numpy as np, casadi as ca
T = dict(matrices=[], solver=[]); real_conic, real_ext = ca.conic, ca.external
class Timed:
    def __init__(self, f, key): self.f, self.key = f, key
    def __call__(self, *a, **k):
        t = time.perf_counter(); r = self.f(*a, **k); T[self.key].append(time.perf_counter() - t); return r
    def __getattr__(self, n): return getattr(self.f, n)
ca.conic = lambda *a, **k: Timed(real_conic(*a, **k), "solver")
def external(name, *a, **k):
    f = real_ext(name, *a, **k); return Timed(f, "matrices") if name == "qp" else f
ca.external = external
import bench, config as c; bench.stamp = lambda s: None
gc.collect(); gc.freeze(); gc.disable()
r = bench.run(bench.Config(controller="NMPC", sees="EKF", nmpc_solver="RTI", duration=6.0))
w = 1e3 * np.asarray(r.solve_time[1:]); m = 1e3 * np.array(T["matrices"]); s = 1e3 * np.array(T["solver"]); n = min(len(w), len(m), len(s)); w, m, s = w[-n:], m[-n:], s[-n:]
print(f"{'today' if 'scratchpad' in root else 'new  '}: {n} OCPs | whole: mean {w.mean():.3f}, median {np.median(w):.3f} | the QP's matrices: {m.mean():.3f}, {np.median(m):.3f} | the QP solver: {s.mean():.3f}, {np.median(s):.3f} | the rest: {(w - m - s).mean():.3f}, {np.median(w - m - s):.3f} ms")
