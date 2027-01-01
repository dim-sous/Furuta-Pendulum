"""The warm start with zero model error: which part of its KKT residual does the shift itself make?"""
import pickle, numpy as np, casadi as ca
M = 404
for n in ("N","A","A2","B"):
    d = pickle.load(open(n+".pkl","rb")); L = d["solves"]; lib = d["library"]["path"]
    nlp = ca.external("nlp", lib)
    free = len(L[0]["x"]) - M
    v0, vN, du, ds, mult = [], [], [], [], []
    jac = ca.external("nlp_jac_g", lib); grad = ca.external("nlp_grad_f", lib)
    for k in range(1, 300, 3):
        i = L[k]["inputs"]; w, p = i["x0"], i["p"]
        g = np.asarray(nlp(w, p)[1]).ravel()
        c = np.abs(g[4:M]).reshape(100,4).max(1); v0.append(max(np.abs(g[:4]).max(), c[:-1].max())); vN.append(c[-1])
        gf = np.asarray(grad(w, p)[-1]).ravel(); Jg = jac(w, p)[-1]
        r = gf + np.asarray(ca.mtimes(Jg.T, i["lam_g0"])).ravel() + i["lam_x0"]
        ds.append(np.abs(r[:M-4]).max()); du.append(np.abs(r[M:]).max()); mult.append(np.abs(i["lam_x0"][M:]).max())
    med = lambda a: "%.2g / %.2g" % (np.median(a), np.max(a))
    print(n, "free inputs", free, "\n  violation, all stages but the last:", med(v0), "\n  violation, last stage:", med(vN),
          "\n  gradient of the Lagrangian wrt inputs:", med(du), " wrt states:", med(ds), "\n  largest input multiplier:", med(mult))
