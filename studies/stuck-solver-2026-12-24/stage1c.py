"""The jump: follow the best plan forward from the predicted state with ever smaller steps, and backward from the state met."""
import sys, numpy as np
from common import *
for name in sys.argv[1:]:
    C = Case(f"{name}.pkl")
    warm = C.warm | dict(max_iter=300)
    best = pickle.load(open(f"{name}.cold.sol", "rb"))
    def follow(guess, tau, target, step, floor):
        out = []
        while abs(tau - target) > 1e-12:
            t = tau + np.sign(target - tau) * min(step, abs(target - tau))
            r = C.solve(warm, guess, p=C.p_pred + t * (C.p - C.p_pred))
            if r["ok"]:
                tau = t; guess = dict(x0=r["x"], lam_g0=r["lam_g"], lam_x0=r["lam_x"])
                out.append((tau, r["f"], dev(states(r["x"]))[-1], r["it"], np.abs(r["lam_g"][:4]).max(), step))
            else:
                step /= 2
                if step < floor: out.append((t, np.nan, np.nan, r["it"], np.nan, step)); break
        return out
    fmt = lambda o: "\n".join(f"      tau {t:.6f}  cost {f:8.3f}  end {e:7.1f} deg  {i:3d} rounds  |d cost/d first state| max {l:9.1f}  step {s:.2g}" for t, f, e, i, l, s in o)
    fw = follow({k: C.inp[k] for k in ("x0", "lam_g0", "lam_x0")}, 0.0, 1.0, 1 / 16, 2.0**-16)
    print(f"{name}: forward from the predicted state (tau 0) towards the state met (tau 1), step halved on each failure\n" + fmt(fw), flush=True)
    bw = follow(dict(x0=best["x"], lam_g0=best["lam_g"], lam_x0=best["lam_x"]), 1.0, 0.0, 1 / 16, 2.0**-16)
    print(f"{name}: backward from the best plan at the state met (tau 1) towards the predicted state (tau 0)\n" + fmt(bw), flush=True)
