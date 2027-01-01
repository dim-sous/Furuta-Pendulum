"""Case 24 (pendulum within 10 deg of upright, soft, started upright): the QP on which HPIPM stops, given to qpOASES too."""
import sys; sys.path.insert(0, "/home/dsous/code/learning/toys/Furuta Pendulum")
import numpy as np, casadi as ca, bench, ocp, config as c; bench.stamp = lambda s: None
log = []; original = ocp.sqp_step
def logged(problem, options):
    step = original(problem, options); exact = original(problem, options | dict(qp="qpoases", qpoases=dict(printLevel="none")))
    def f(w, p):
        new, s = step(w, p); other, so = exact(w, p)
        log.append(dict(w=w.copy(), p=p.copy(), new=new, s=s, other=other, so=so, problem=problem)); return (new, s)
    return f
ocp.sqp_step = logged
more = dict(eval(a) for a in sys.argv[1:])
k = dict(controller="NMPC", sees="EKF", nmpc_solver="RTI", duration=0.05, alpha0=180.0, nmpc_alpha_min=170.0, nmpc_alpha_max=190.0, nmpc_soft=True) | more
r = bench.run(bench.Config(**k))
for i, e in enumerate(log):
    P = e["problem"]; d = np.abs(e["new"] - e["other"])
    print(f"QP {i + 1} at t = {0.005 * (i + 1):.3f} s: HPIPM {e['s']['status']}, {e['s']['qp_iterations']} iterations | qpOASES {e['so']['status']} | steps apart: states {d[P.at['x']].max():.1e}, inputs {d[P.at['u']].max():.1e}, slack variables {d[P.at['e']].max():.1e} | slack variables from {e['other'][P.at['e']].min():.2e} to {e['other'][P.at['e']].max():.2e}; pendulum's angle in the plan {np.rad2deg(e['w'][P.at['x'][:, 1]]).min():.3f} to {np.rad2deg(e['w'][P.at['x'][:, 1]]).max():.3f} deg")
print("failed checks:", [m[:110] for m in r.failed_checks])
