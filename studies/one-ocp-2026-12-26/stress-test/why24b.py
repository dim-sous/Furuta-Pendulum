"""Case 24: HPIPM's own statistics on the QP it does not finish, and the same closed loop with qpOASES as the QP solver."""
import sys; sys.path.insert(0, "/home/dsous/code/learning/toys/Furuta Pendulum")
import numpy as np, casadi as ca, bench, ocp, config as c; bench.stamp = lambda s: None
real = ca.conic; made = []
def conic(*a, **k):
    f = real(*a, **k); made.append(f); return f
ca.conic = conic
k = dict(controller="NMPC", sees="EKF", nmpc_solver="RTI", duration=0.05, alpha0=180.0, nmpc_alpha_min=170.0, nmpc_alpha_max=190.0, nmpc_soft=True)
r = bench.run(bench.Config(**k)); s = made[-1].stats()
print("HPIPM's statistics after the QP it stops on:", {key: (v if not hasattr(v, '__len__') or isinstance(v, str) else f'<{len(v)}>') for key, v in s.items()})
ca.conic = real
c.NMPC["options"] = c.NMPC["options"] | dict(qp="qpoases", qpoases=dict(printLevel="none"))
r2 = bench.run(bench.Config(**k | dict(duration=1.0, tap_size=0.02, tap_time=0.5)))
print("the same closed loop with qpOASES, 1 s with a tap of 20 mN m at 0.5 s: failed checks", [m[:80] for m in r2.failed_checks], "| samples", len(r2.u), "| pendulum's largest angle from upright", round(float(np.rad2deg(np.abs(r2.x[:, 1] - np.pi).max())), 2), "deg")
