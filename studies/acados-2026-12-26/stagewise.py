"""Hessian and Jacobian options for nlpsol, the dynamics' part built from the sensitivities of each RK4 evaluation."""
import re, sys, casadi as ca, numpy as np
src = open(sys.path[0] + "/sens.py").read() if False else None
def stage_functions(S):
    text = open(S + "/sens.py").read(); space = {}
    head = text[:text.index("jobs = []")].replace("S = sys.argv[1]; sys.path.insert(0, S + \"/after\")", "")
    exec(head, space); return space["fs"]["hess_stagewise"], ca.Function("jx", [space["vs"]], ca.cse([space["X"], ca.densify(space["Sx"])]))
def options(S, nlp, xi, gi, auto):
    """xi: n x 5 places of (x_k, u_k) in the decision variables; gi: n x 4 rows of x_{k+1} - F(x_k, u_k); auto: a solver with CasADi's own derivatives"""
    hs, jx = stage_functions(S); n, nx, ng = len(xi), nlp["x"].numel(), nlp["g"].numel(); w, p = nlp["x"], nlp["p"]
    names = {q: auto.get_function(q) for q in ("nlp_hess_l", "nlp_jac_g")}
    W = ca.reshape(w[xi.ravel().tolist()], 5, n); lf, lg = ca.MX.sym("lam_f"), ca.MX.sym("lam_g", ng)
    Hn = hs.map(n)(W, -ca.reshape(lg[gi.ravel().tolist()], 4, n)); up = [(i, j) for j in range(5) for i in range(j + 1)]
    rows = [int(xi[k, i]) for k in range(n) for i, j in up]; cols = [int(xi[k, j]) for k in range(n) for i, j in up]; at = [25 * k + 5 * j + i if False else k * 5 * 5 + j * 5 + i for k in range(n) for i, j in up]
    order = np.lexsort((rows, cols)); sp = ca.Sparsity.triplet(nx, nx, [rows[o] for o in order], [cols[o] for o in order])
    Hd = ca.MX(sp, ca.vec(Hn)[[at[o] for o in order]]) if False else None
    dense = ca.vec(ca.densify(Hn)); Hd = ca.MX(sp, dense[[at[o] for o in order]])
    Hc = ca.triu(ca.hessian(nlp["f"], w)[0]); ho = names["nlp_hess_l"].name_out(); print("    outputs of the Hessian function:", ho)
    parts = [lf * Hc + Hd] if len(ho) == 1 else None
    Xn, Jn = jx.map(n)(W); rows = [int(gi[k, i]) for k in range(n) for j in range(5) for i in range(4)]; cols = [int(xi[k, j]) for k in range(n) for j in range(5) for i in range(4)]
    order = np.lexsort((rows, cols)); sj = ca.Sparsity.triplet(ng, nx, [rows[o] for o in order], [cols[o] for o in order]); Jd = ca.MX(sj, -ca.vec(ca.densify(Jn))[[int(o) for o in order]])
    probe = ca.Function("probe", [w, p], [names["nlp_jac_g"](w, p)[1] - Jd]); rng = np.random.default_rng(1); pts = [(rng.normal(size=nx) * .3, rng.normal(size=p.numel()) * .3) for _ in range(2)]
    A, B = (np.asarray(ca.DM(probe(*q)).full()) for q in pts); lin = np.round(A, 9); assert np.abs(A - lin).max() < 1e-9 and np.abs(B - lin).max() < 1e-9
    g = names["nlp_jac_g"](w, p)[0]; J = ca.Function("nlp_jac_g", [w, p], [nlp["g"], ca.sparsify(ca.DM(lin)) + Jd], names["nlp_jac_g"].name_in(), names["nlp_jac_g"].name_out())
    if parts is None: parts = [lf * ca.gradient(nlp["f"], w) + J(w, p)[1].T @ lg if "grad" in o else lf * Hc + Hd for o in ho]
    H = ca.Function("nlp_hess_l", [w, p, lf, lg], parts, names["nlp_hess_l"].name_in(), ho); last = lambda r: (r[-1] if isinstance(r, (tuple, list)) else r).full()
    a = [*pts[0], 1.7, rng.normal(size=ng)]; h0, h1 = last(names["nlp_hess_l"](*a)), last(H(*a)); print(f"    Hessian against CasADi's {np.abs(h0 - h1).max() / np.abs(h0).max():.0e}, Jacobian {np.abs(names['nlp_jac_g'](*a[:2])[1].full() - J(*a[:2])[1].full()).max():.0e}")
    return dict(hess_lag=H, jac_g=J)
