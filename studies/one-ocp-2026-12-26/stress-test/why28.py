"""An RTI closed loop that stops: what the SQP steps looked like before. usage: why28.py "dict(bench settings)" [n last]"""
import sys; sys.path.insert(0, "/home/dsous/code/learning/toys/Furuta Pendulum")
import numpy as np, bench, ocp, config as c; bench.stamp = lambda s: None
log = []; original = ocp.sqp_step
def logged(problem, options):
    step = original(problem, options)
    def f(w, p):
        new, s = step(w, p); X = new[problem.at["x"]]
        log.append((np.abs(new - w)[problem.at["x"][:, :2]].max(), np.abs(new - w)[problem.at["u"]].max(), np.abs(X[:, 2:4]).max(), s["qp_iterations"], s["status"], problem.value(new, p), np.isfinite(p).all(), np.rad2deg(p[1]), p[2], p[3])); return new, s
    return f
ocp.sqp_step = logged
k = dict(controller="NMPC", sees="EKF", nmpc_solver="RTI") | eval(sys.argv[1]); last = int(sys.argv[2]) if len(sys.argv) > 2 else 12
r = bench.run(bench.Config(**k)); n = len(log)
print("failed:", [m[:100] for m in r.failed_checks][:1], "| true state at the end [deg, deg/s]:", np.round(np.rad2deg(r.x[-2]), 1) if len(r.x) > 1 else None)
print("  t [s]   step: angles [deg]  inputs [mN m] | largest predicted angular velocity [rad/s] | QP its | objective of the plan | estimate: pendulum [deg], angular velocities [rad/s] | status")
for i in range(max(0, n - last), n):
    a, u, v, its, st, J, fin, al, w1, w2 = log[i]
    print(f"  {0.005 * (i + 1):.3f}   {np.rad2deg(a):10.2f}   {1e3 * u:8.2f} | {v:10.1f} | {its:3d} | {J:12.2f} | {al:8.2f} {w1:8.2f} {w2:8.2f} finite {fin} | {st}")
