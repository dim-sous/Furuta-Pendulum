"""Three facts that the issues state and the first check did not print: the sign of the input held at its bound, and whether the pendulum stays at the unstable equilibrium."""
import sys; sys.path.insert(0, "/home/dsous/code/learning/toys/Furuta Pendulum")
import numpy as np, bench; bench.stamp = lambda s: None
def show(label, **k):
    r = bench.run(bench.Config(controller="NMPC", sees="EKF", duration=10.0, **k)); x = np.asarray(r.x); u = np.asarray(r.u); n = len(u)
    away = np.rad2deg(np.abs(np.angle(np.exp(1j * (x[:n, 1] - np.pi)))))          # deg from the unstable equilibrium
    last = np.nonzero(away > 10)[0]
    print(f"{label}: failed {len(r.failed_checks)} | u: min {1e3 * u.min():.3f}, max {1e3 * u.max():.3f} mN m; at +max in {100 * np.mean(np.isclose(u, u.max(), atol=1e-7)):.1f} %, at min in {100 * np.mean(np.isclose(u, u.min(), atol=1e-7)):.1f} % of samples; first samples {np.round(1e3 * u[:3], 2)} | first_upright {r.numbers.get('first_upright')}, upright_for_good {r.numbers.get('upright_for_good')} | last time more than 10 deg from the unstable equilibrium: {r.t[last[-1]] if len(last) else None} s | arm: {np.rad2deg(x[:n, 0].min()):.0f} to {np.rad2deg(x[:n, 0].max()):.0f} deg", flush=True)
show("pendulum 15 % shorter, IPOPT", l_pend=0.10965)
show("input within +-20 mN m, RTI", nmpc_u_min=-0.02, nmpc_u_max=0.02, nmpc_solver="RTI")
show("input within +-20 mN m, IPOPT", nmpc_u_min=-0.02, nmpc_u_max=0.02)
