"""Case B between tau 0.53125 and 0.5625: is the best plan continuous there? Forward and backward in small steps."""
import numpy as np
from common import *
C = Case("B.pkl"); warm = C.warm | dict(max_iter=300)
def at(guess, t):
    return C.solve(warm, guess, p=C.p_pred + t * (C.p - C.p_pred))
def path(guess, taus):
    out = []
    for t in taus:
        r = at(guess, t)
        out.append((t, r))
        if r["ok"]: guess = dict(x0=r["x"], lam_g0=r["lam_g"], lam_x0=r["lam_x"])
    return out, guess
g = {k: C.inp[k] for k in ("x0", "lam_g0", "lam_x0")}
_, g_lo = path(g, np.arange(1, 18) / 32)                    # up to 0.53125
grid = 0.53125 + np.arange(1, 17) / 512
fw, g_hi = path(g_lo, grid)
bw, _ = path(g_hi, grid[::-1][1:])
B = {round(t, 6): r for t, r in bw}
print("tau, pendulum-rate surprise so far [deg/s] | forward: status, rounds, cost, end [deg] | backward: the same")
for t, r in fw:
    b = B.get(round(t, 6))
    s = lambda r: f"{'ok  ' if r['ok'] else 'FAIL'} {r['it']:3d} {r['f']:8.3f} {dev(states(r['x']))[-1]:7.1f}" if r else "   (start)"
    print(f"  {t:.5f}  {np.rad2deg(t*(C.p[3]-C.p_pred[3])):6.3f} | {s(r)} | {s(b)}", flush=True)
