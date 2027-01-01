"""Where the time of IPOPT's OCPs goes in a closed loop (swing-up, EKF, 6 s): the OCP's functions, and IPOPT's own work."""
import sys, time, gc; root = sys.argv[1]; sys.path.insert(0, root)
import numpy as np, casadi as ca
rows = []; real = ca.nlpsol
class Timed:
    def __init__(self, f): self.f = f
    def __call__(self, *a, **k):
        t = time.perf_counter(); r = self.f(*a, **k); dt = time.perf_counter() - t; s = self.f.stats()
        rows.append((dt, s["iter_count"], *(s.get(f"t_wall_nlp_{n}", 0.0) for n in ("f", "g", "grad_f", "jac_g", "hess_l")), s.get("t_wall_total", np.nan))); return r
    def __getattr__(self, n): return getattr(self.f, n)
ca.nlpsol = lambda *a, **k: Timed(real(*a, **k))
import bench, config as c; bench.stamp = lambda s: None
gc.collect(); gc.freeze(); gc.disable()
r = bench.run(bench.Config(controller="NMPC", sees="EKF", nmpc_solver="IPOPT", duration=6.0))
R = 1e3 * np.array(rows)[1:]; it = np.array(rows)[1:, 1]; fn = R[:, 2:7].sum(1)
w = 1e3 * np.asarray(r.solve_time[1:])
print(f"{'today' if 'scratchpad' in root else 'new  '}: {len(R)} OCPs, {it.sum():.0f} iterations | per OCP: whole {w.mean():.3f} ms | the OCP's functions {fn.mean():.3f} (f {R[:, 2].mean():.3f}, g {R[:, 3].mean():.3f}, grad f {R[:, 4].mean():.3f}, jac g {R[:, 5].mean():.3f}, Hessian {R[:, 6].mean():.3f}) | IPOPT's own work {(R[:, 0] - fn).mean():.3f} | outside the solver's call {(w - R[:, 0]).mean():.3f} ms || per iteration: functions {fn.sum() / it.sum():.3f}, IPOPT's own {(R[:, 0] - fn).sum() / it.sum():.3f} ms")
