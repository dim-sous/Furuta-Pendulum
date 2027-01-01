"""Where the time of the QP's matrices goes: each output alone, compiled; and the dynamics' Jacobian per stage."""
import sys, time; sys.path.insert(0, "/home/dsous/code/learning/toys/Furuta Pendulum")
import numpy as np, casadi as ca, config as c, ocp
P = ocp.problem(**{k: v for k, v in c.NMPC.items() if k not in ("solver", "options", "preview")})
J = ca.jacobian(P.y, P.w); H, grad, A = J.T @ P.W @ J, J.T @ P.W @ P.y + P.q, ca.jacobian(P.g, P.w)
sp = ca.jacobian_sparsity(P.g, P.w)
print("colours of the constraints' Jacobian, forward:", sp.uni_coloring().size2(), "| of the cost's residual Jacobian:", ca.jacobian_sparsity(P.y, P.w).uni_coloring().size2())
x0 = np.array([0.1, np.deg2rad(165), -0.5, 2.0]); rng = np.random.default_rng(0)
p = P.pack(state=x0, previous_input=0.01, references=np.zeros(P.n + 1)); w = P.guess(p) + 0.01 * rng.normal(size=P.w.numel())
def timed(name, outs, args=(P.w, P.p), vals=(w, p), fname="qp"):
    f = ca.Function(fname, list(args), outs); g = ca.external(fname, ocp._compiled([f])); ts = []
    for _ in range(600):
        t = time.perf_counter(); g(*vals); ts.append(time.perf_counter() - t)
    print(f"  {name:44s} least {1e3 * min(ts):.3f} ms, median {1e3 * np.median(ts):.3f} ms; {f.n_instructions()} instructions")
timed("all four (as in sqp_step)", [H, grad, A, P.g])
timed("Hessian and gradient", [H, grad]); timed("constraints' Jacobian", [A]); timed("constraints", [P.g]); timed("Jacobian and constraints", [A, P.g])
# the same dynamics, differentiated per stage: F's Jacobian with respect to (x, u), mapped over the stages
F = ocp._over_a_period(c.NMPC["period"], c.NMPC["substeps"], c.NMPC["friction_arm"], c.NMPC["friction_pend"], False, False)
x, u = ca.MX.sym("x", 4), ca.MX.sym("u"); nxt = F(x, u)
stage = ca.Function("stage", [x, u], [nxt, ca.jacobian(nxt, ca.vertcat(x, u))])
X, U = ca.MX.sym("X", 4, P.n), ca.MX.sym("U", 1, P.n); Xv, Uv = rng.normal(size=(4, P.n)), 0.01 * rng.normal(size=(1, P.n))
timed("per stage: F and its Jacobian, mapped", list(stage.map(P.n)(X, U)), args=(X, U), vals=(Xv, Uv), fname="st")
timed("per stage: F alone, mapped", [F.map(P.n)(X, U)], args=(X, U), vals=(Xv, Uv), fname="fm")
