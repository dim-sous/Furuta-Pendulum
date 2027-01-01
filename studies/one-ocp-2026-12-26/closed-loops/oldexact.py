"""Today's code, RTI with input limits -30..45 mN m, the true state, 0.3 s: each QP solved by HPIPM (as the code does)
and, from the same plan, exactly by qpOASES."""
import sys; S = sys.argv[1]; sys.path.insert(0, S)
import numpy as np, casadi as ca
real = ca.conic; log = []
class Both:
    def __init__(self, name, kind, qp, opts):
        self.fast = real(name, kind, qp, opts); self.exact = real(name + "_exact", "qpoases", qp, dict(printLevel="none", error_on_fail=False))
    def __call__(self, **k):
        a = self.fast(**k); b = self.exact(**k)
        xa, xb = np.asarray(a["x"]).ravel(), np.asarray(b["x"]).ravel()
        log.append((xa[5], xb[5], self.fast.stats()["iter_count"], self.exact.stats()["success"]))   # du_0 is the sixth unknown
        return a
    def stats(self): return self.fast.stats()
ca.conic = Both
import bench, config as c; bench.stamp = lambda s: None
r = bench.run(bench.Config(controller="NMPC", sees="truth", nmpc_solver="RTI", duration=0.3, nmpc_u_min=-0.03, nmpc_u_max=0.045))
L = np.array(log, dtype=float); gap = np.abs(L[:, 0] - L[:, 1])
print(f"today's code: {len(L)} QPs, qpOASES solved {int(L[:, 3].sum())}; HPIPM's first step apart from the exact one: largest {gap.max():.1e} N m at OCP {int(gap.argmax()) + 1} (t = {0.005 * (gap.argmax() + 1):.3f} s), over 1e-6 in {int((gap > 1e-6).sum())}")
for k in np.argsort(gap)[::-1][:3]:
    print(f"   t = {0.005 * (k + 1):.3f} s: applied input {1e3 * r.u[5 * (k + 1)]:.4f} mN m; HPIPM's step in u_0 {1e3 * L[k, 0]:.4f}, the exact step {1e3 * L[k, 1]:.4f} mN m; {int(L[k, 2])} HPIPM iterations")
