"""The plain commands that the three issues give, checked: each reproduces what its issue says."""
import sys; sys.path.insert(0, "/home/dsous/code/learning/toys/Furuta Pendulum")
import numpy as np, bench; bench.stamp = lambda s: None
def show(label, **k):
    r = bench.run(bench.Config(controller="NMPC", sees="EKF", **k)); x = np.asarray(r.x); n = len(r.u)
    up = np.rad2deg(np.abs((x[:n, 1] % (2 * np.pi)) - np.pi))
    print(f"{label}: ends at t = {r.t[n - 1] if n else 0:.3f} s | failed: {[m[:95] for m in r.failed_checks][:1]} | arm turned at most {np.rad2deg(np.abs(x[:n, 0])).max():.0f} deg | pendulum from hanging: {np.rad2deg(x[:n, 1].min()):.0f} to {np.rad2deg(x[:n, 1].max()):.0f} deg | first upright {r.numbers.get('first_upright')} | torque at a limit in {100 * np.mean(np.isclose(np.abs(r.u), np.abs(r.u).max(), atol=1e-6)):.0f} % of samples", flush=True)
show("soft limit on the pendulum, RTI", duration=10.0, alpha0=180.0, nmpc_alpha_min=170.0, nmpc_alpha_max=190.0, nmpc_soft=True, nmpc_solver="RTI")
show("soft limit on the pendulum, IPOPT", duration=10.0, alpha0=180.0, nmpc_alpha_min=170.0, nmpc_alpha_max=190.0, nmpc_soft=True)
show("pendulum 15 % shorter, RTI", duration=10.0, l_pend=0.10965, nmpc_solver="RTI")
show("pendulum 15 % shorter, IPOPT", duration=10.0, l_pend=0.10965)
show("torque within +-20 mN m, RTI", duration=10.0, nmpc_u_min=-0.02, nmpc_u_max=0.02, nmpc_solver="RTI")
show("torque within +-20 mN m, IPOPT", duration=10.0, nmpc_u_min=-0.02, nmpc_u_max=0.02)
