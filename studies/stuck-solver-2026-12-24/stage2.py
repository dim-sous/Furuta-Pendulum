"""Questions 9 and 10 on a saved stuck solve: SQP (CasADi's) and a penalty on the model equations. Runs uncompiled."""
import sys, time, json, pickle
import numpy as np
import casadi as ca
name = sys.argv[1]; what = sys.argv[2:]
sys.path.insert(0, sys.argv[0].rsplit("/", 1)[0]); sys.path.insert(0, sys.argv[0].rsplit("/", 1)[0] + "/../f6")
from common import *
C = Case(f"{name}.pkl")
orig, grabbed = ca.nlpsol, {}
def patched(n, plugin, problem, opts=None):
    if n == "nlp": grabbed["nlp"] = problem
    return orig(n, plugin, problem, opts or {})
ca.nlpsol = patched
import bench
bench._controller(bench.Config(**C.d["settings"]))
ca.nlpsol = orig
nlp = grabbed["nlp"]
best = pickle.load(open(f"{name}.cold.sol", "rb")); fbest = float(best["f"][0])
print(f"{name}: best plan cost {fbest:.3f}; its largest multiplier of the model equations {np.abs(best['lam_g'][:M]).max():.1f}", flush=True)
g0 = {k: C.inp[k] for k in ("x0", "lam_g0", "lam_x0")}
def report(tag, s, sol, t0, nx=None):
    st = s.stats(); w = np.asarray(sol["x"]).ravel()[:len(C.inp["x0"])]
    f, g = C.fg(w)
    same = ("same optimum" if abs(f - fbest) < 1e-3 * fbest else "OTHER point") if st["success"] else ""
    print(f"   {name} {tag:62s} {st['return_status']:30s} {st.get('iter_count', -1):4d} rounds  {time.time()-t0:6.1f} s  cost {f:9.3f}  model error {np.abs(g[:M]).max():8.2g}  "
          f"end {dev(states(w))[-1]:7.1f} deg  {same}", flush=True)
    return w

if "sqp" in what:
    quiet = dict(print_header=False, print_iteration=False, print_status=False, print_time=False)
    base = dict(quiet, hessian_approximation="exact", max_iter=100, tol_pr=1e-7, tol_du=1e-7)
    qr = dict(qpsol="qrqp", qpsol_options=dict(print_iter=False, print_header=False, error_on_fail=False))
    variants = [("9 SQP, QP by qrqp, Hessian regularized", base | qr | dict(convexify_strategy="regularize")),
                ("9 SQP, qrqp, regularized, elastic mode", base | qr | dict(convexify_strategy="regularize", elastic_mode=True)),
                ("9 SQP, qrqp, regularized, full steps (no line search)", base | qr | dict(convexify_strategy="regularize", max_iter_ls=0)),
                ("9 SQP, qrqp, eigen-reflect", base | qr | dict(convexify_strategy="eigen-reflect")),
                ("9 SQP, QP by qpoases, regularized", base | dict(qpsol="qpoases", qpsol_options=dict(printLevel="none", error_on_fail=False), convexify_strategy="regularize")),
                ("9 SQP, QP by osqp, regularized", base | dict(qpsol="osqp", qpsol_options=dict(error_on_fail=False, osqp=dict(verbose=False)), convexify_strategy="regularize")),
                ("9 blockSQP, its defaults", dict(print_time=False, print_header=False, print_iteration=False, max_iter=100))]
    for tag, o in variants:
        try:
            t0 = time.time(); s = orig("s", "blocksqp" if "blockSQP" in tag else "sqpmethod", nlp, o)
            sol = s(**g0, p=C.p, **C.bounds); report(tag, s, sol, t0)
        except Exception as e:
            print(f"   {name} {tag}: stopped ({str(e)[:160]})", flush=True)

if "penalty" in what:
    nc = M - 4
    sp, sn, rho = ca.MX.sym("sp", nc), ca.MX.sym("sn", nc), ca.MX.sym("rho")
    g = nlp["g"]
    relaxed = dict(x=ca.vertcat(nlp["x"], sp, sn), p=ca.vertcat(nlp["p"], rho), f=nlp["f"] + rho * (ca.sum1(sp) + ca.sum1(sn)),
                   g=ca.vertcat(g[:4], g[4:M] - sp + sn, g[M:]))
    lbx, ubx = np.r_[C.bounds["lbx"], np.zeros(2 * nc)], np.r_[C.bounds["ubx"], np.full(2 * nc, np.inf)]
    c0 = C.fg(C.inp["x0"])[1][4:M]; lam_c = C.inp["lam_g0"][4:M]
    for r in (1e4, 1e5):
        for start in ("slacks zero", "slacks = the start's model error"):
            for stag, o in (("warm settings", C.warm), ("first solve's settings", C.cold)):
                a, b = (np.zeros(nc), np.zeros(nc)) if start == "slacks zero" else (np.maximum(c0, 0), np.maximum(-c0, 0))
                guess = dict(x0=np.r_[C.inp["x0"], a, b])
                if stag == "warm settings":
                    guess |= dict(lam_g0=C.inp["lam_g0"], lam_x0=np.r_[C.inp["lam_x0"], lam_c - r, -lam_c - r])
                tag = f"10 penalty weight {r:g}, {start}, {stag}"
                try:
                    t0 = time.time()
                    s = orig("s", "ipopt", relaxed, {"print_time": False, "ipopt": o | dict(max_iter=300, max_cpu_time=400.0)})
                    sol = s(**guess, p=np.r_[C.p, r], lbx=lbx, ubx=ubx, lbg=C.bounds["lbg"], ubg=C.bounds["ubg"])
                    w = np.asarray(sol["x"]).ravel()
                    report(tag + f" [slack left {w[len(C.inp['x0']):].sum():.2g}]", s, sol, t0)
                except Exception as e:
                    print(f"   {name} {tag}: stopped ({str(e)[:160]})", flush=True)
