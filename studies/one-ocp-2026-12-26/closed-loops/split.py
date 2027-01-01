"""The QP's matrices of one SQP step, three ways of taking the constraints' Jacobian; compiled, least and median of 400."""
import sys, time; sys.path.insert(0, "/home/dsous/code/learning/toys/Furuta Pendulum")
import numpy as np, casadi as ca, config as c, ocp
more = dict(eval(a) for a in sys.argv[1:]) if len(sys.argv) > 1 else {}
P = ocp.problem(**{k: v for k, v in (c.NMPC | more).items() if k not in ("solver", "options", "preview")})
J = ca.jacobian(P.y, P.w); H, grad = J.T @ P.W @ J, J.T @ P.W @ P.y + P.q
whole = ca.jacobian(P.g, P.w)
const, lin, nonlin = ca.separate_linear(P.g, P.w, P.p)
split = ca.jacobian(lin, P.w) + ca.jacobian(nonlin, P.w)
print("unknowns", P.w.numel(), "rows", P.g.numel(), "| nonzeros of the Jacobian: whole", whole.nnz(), "split", split.nnz(), "| of the nonlinear part alone", ca.jacobian(nonlin, P.w).nnz())
variants = {"whole": whole, "split": split}
rng = np.random.default_rng(0)
x0 = np.array([0.1, np.deg2rad(165), -0.5, 2.0]); names = P.parameters
vals = dict(state=x0, previous_input=0.01, references=np.zeros(P.n + 1)) | ({"length": 1.05} if "length" in names else {}) | ({"disturbance": 0.003} if "disturbance" in names else {})
p = P.pack(**vals); w = P.guess(p) + 0.01 * rng.normal(size=P.w.numel())
out = {}
for name, A in variants.items():
    f = ca.Function("qp", [P.w, P.p], [H, grad, A, P.g]); g = ca.external("qp", ocp._compiled([f]))
    ts = []
    for _ in range(400):
        t = time.perf_counter(); r = g(w, p); ts.append(time.perf_counter() - t)
    out[name] = r[2]
    print(f"  {name:6s}: least {1e3 * min(ts):.3f} ms, median {1e3 * np.median(ts):.3f} ms; operations in the function: {f.n_instructions()}")
print("  largest difference between the two Jacobians:", float(ca.mmax(ca.fabs(ca.DM(out["whole"]) - ca.DM(out["split"])))))
