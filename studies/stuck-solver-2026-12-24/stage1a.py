"""Questions 1-4: the full step, the amplification, the earlier plans."""
import sys, numpy as np, casadi as ca
from common import *
np.set_printoptions(precision=3, suppress=True, linewidth=220)
A = Case("A.pkl")

# --- 1. iterates of the stuck solve
class It(ca.Callback):
    def __init__(self, nx, ng):
        ca.Callback.__init__(self); self.nx, self.ng, self.xs = nx, ng, []
        self.construct("it", {})
    def get_n_in(self): return ca.nlpsol_n_out()
    def get_n_out(self): return 1
    def get_name_in(self, i): return ca.nlpsol_out(i)
    def get_name_out(self, i): return "ret"
    def get_sparsity_in(self, i):
        n = ca.nlpsol_out(i)
        if n == "f": return ca.Sparsity.scalar()
        if n in ("x", "lam_x"): return ca.Sparsity.dense(self.nx)
        if n in ("g", "lam_g"): return ca.Sparsity.dense(self.ng)
        return ca.Sparsity(0, 0)
    def eval(self, arg):
        self.xs.append(np.asarray(arg[0]).ravel().copy()); return [0]
cb = It(len(A.inp["x0"]), len(A.inp["lbg"]))
guess = {k: A.inp[k] for k in ("x0", "lam_g0", "lam_x0")}
r = A.solve(A.warm | dict(max_iter=40), guess, extra={"iteration_callback": cb})
print("1. iterates of the stuck solve of A (IPOPT's rounds 20-27; round 24 is the first full step it tries)")
for i in range(20, 28):
    w = cb.xs[i]; f, g = A.fg(w); X = states(w); c = np.abs(g[4:M]).reshape(N, 4).max(1)
    print(f"   round {i}: cost {f:8.3f}, model error max {np.abs(g[:M]).max():9.3g} (worst interval {c.argmax()}), "
          f"pendulum from upright at end {dev(X)[-1]:7.1f} deg, closest {np.abs(dev(X)).min():5.1f} deg, torques moved by {np.abs(w[M:]-A.inp['x0'][M:]).max():.2g}")

# --- 2. amplification along the old plan (the start's torques), by central differences on the rollout
for name, C in (("A", A), ("B", Case("B.pkl"))):
    tq = C.inp["x0"][M:]; x0 = C.p_pred[:4]
    X = C.rollout(x0, tq, C.p_pred)
    def jac(k0):
        J = np.zeros((4, 4)); e = 1e-7
        for j in range(4):
            dx = np.zeros(4); dx[j] = e
            # roll out from node k0: shift by using torques from k0 on is not possible through the problem; perturb node 0 instead
            J[:, j] = (C.rollout(x0 + dx, tq, C.p_pred)[-1] - C.rollout(x0 - dx, tq, C.p_pred)[-1]) / (2 * e)
        return J
    J = jac(0)
    print(f"\n2. case {name}: d(end state)/d(first state) along the old plan, 0.5 s: largest singular value {np.linalg.svd(J)[1][0]:.4g}")
    print("   d(end pendulum angle)/d(first pendulum rate) =", f"{J[1,3]:.4g} rad per rad/s;  d(end pendulum rate)/d(first pendulum rate) = {J[3,3]:.4g}")
    print("   rows = end [arm, pendulum, arm rate, pendulum rate], columns = first, same order:\n", J)
    # the curve: rollout with the same torques, the state moved from predicted (0) to met (1) and beyond
    print(f"   rollout of the old plan's torques from states between predicted (0) and met (1): tau, cost, pendulum from upright at end [deg]")
    for tau in (-1, -0.5, 0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1, 1.5, 2):
        pt = C.p_pred + tau * (C.p - C.p_pred)
        Xr = C.rollout(pt[:4], tq, pt); f, g = C.fg(np.r_[Xr.ravel(), tq], pt)
        print(f"      {tau:5.2f}  {f:8.3f}  {dev(Xr)[-1]:8.1f}   closest {np.abs(dev(Xr)).min():5.1f}")

# --- 3, 4. the last solves of each run
for name, C in (("A", A), ("B", Case("B.pkl"))):
    sv = C.d["solves"]
    print(f"\n3/4. case {name}, the last 26 solves: t [s], rounds, best cost, cost of keeping the old plan (its torques shifted, simulated from the state met), "
          "pendulum at end / closest [deg], first torques of the best plan")
    for i in range(len(sv) - 27, len(sv) - 1):
        s = sv[i]; p = s["inputs"]["p"]; X = states(s["x"]); tq = s["x"][M:]
        if s["solver"] == "warm":
            tq0 = s["inputs"]["x0"][M:]; Xk = C.rollout(p[:4], tq0, p); keep = C.fg(np.r_[Xk.ravel(), tq0], p)[0]
            du = tq0[0] - p[4]
        else: keep = np.nan
        print(f"   {0.005*i:5.3f} {s['iterations']:4d} {float(s['f'][0]):8.3f} {keep:8.3f}   {dev(X)[-1]:7.1f} / {np.abs(dev(X)).min():5.1f}   {np.round(tq[:6],4)}")
