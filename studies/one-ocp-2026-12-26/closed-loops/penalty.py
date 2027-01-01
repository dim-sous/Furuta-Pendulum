"""Does CasADi's option jac_penalty on the stage map F (or on its RK4 step) shorten the derivatives? Compiled, least of 600.
usage: penalty.py which value   (which: none | F | rk4 | both)"""
import sys, time; sys.path.insert(0, "/home/dsous/code/learning/toys/Furuta Pendulum")
import numpy as np, casadi as ca
which, value = sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 0.0
real = ca.Function
def Function(name, *a, **k):
    if isinstance(name, str) and ((name == "F" and which in ("F", "both")) or (name == "rk4" and which in ("rk4", "both"))) and len(a) == 2:
        return real(name, *a, dict(jac_penalty=value))
    return real(name, *a, **k)
ca.Function = Function
import config as c, ocp
P = ocp.problem(**{k: v for k, v in c.NMPC.items() if k not in ("solver", "options", "preview")})
J = ca.jacobian(P.y, P.w); H, grad, A = J.T @ P.W @ J, J.T @ P.W @ P.y + P.q, ca.jacobian(P.g, P.w)
x0 = np.array([0.1, np.deg2rad(165), -0.5, 2.0]); rng = np.random.default_rng(0)
p = P.pack(state=x0, previous_input=0.01, references=np.zeros(P.n + 1)); w = P.guess(p) + 0.01 * rng.normal(size=P.w.numel())
def timed(g, vals, n=600):
    ts = []
    for _ in range(n):
        t = time.perf_counter(); r = g(*vals); ts.append(time.perf_counter() - t)
    return 1e3 * min(ts), 1e3 * np.median(ts), r
f = real("qp", [P.w, P.p], [H, grad, A, P.g]); t0 = time.perf_counter(); g = ca.external("qp", ocp._compiled([f])); tc = time.perf_counter() - t0
lo, med, r = timed(g, (w, p)); line = f"{which:5s} {value:4.1f} | QP's matrices: least {lo:.3f}, median {med:.3f} ms (compiled in {tc:.1f} s)"
check = float(np.abs(np.asarray(ca.DM(r[2]))).sum()), float(np.abs(np.asarray(ca.DM(r[0]))).sum())
nlp = dict(x=P.w, p=P.p, f=P.cost, g=P.g); solver = ca.nlpsol("nlp", "ipopt", nlp, dict(ipopt=dict(print_level=0), print_time=False))
names = list(solver.get_function()); t0 = time.perf_counter(); lib = ocp._compiled([solver.oracle(), *(solver.get_function(n) for n in names)]); tc = time.perf_counter() - t0
total = 0
for n in ("nlp_jac_g", "nlp_hess_l", "nlp_grad_f", "nlp_g", "nlp_f"):
    e = ca.external(n, lib); args = [rng.normal(size=e.size_in(i)) * 0.1 for i in range(e.n_in())]
    lo, med, r = timed(e, args, 300); line += f" | {n[4:]} {lo:.3f}"; total += lo
    if n == "nlp_hess_l": check += (float(np.abs(np.asarray(ca.DM(r if not isinstance(r, (list, tuple)) else r[0]))).sum()),)
print(line + f" | the five together {total:.3f} ms (compiled in {tc:.1f} s) | sums {check[0]:.9g} {check[1]:.9g} {check[2]:.9g}")
