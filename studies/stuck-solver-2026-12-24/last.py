import pickle, numpy as np
from common import *
C = Case("B.pkl"); k = pickle.load(open("runs2/B_ref_x.stuck", "rb"))
C.p = k["p"]; C.bounds = k["b"]; tq = k["x0"][M:]
np.set_printoptions(precision=3, suppress=True, linewidth=200)
print("state met [arm, pendulum, rates] rad:", k["p"][:4], " pendulum from upright", dev(k["p"][:4][None])[0], "deg; predicted:", k["x0"][:4], " surprise:", k["p"][:4]-k["x0"][:4])
def line(tag, r):
    print(f"   {tag:70s} {r['status']:28s} {r['it']:4d} rounds  cost {r['f']:9.3f}  model error {np.abs(r['g'][:M]).max():8.2g}  end {dev(states(r['x']))[-1]:7.1f} deg", flush=True)
x = k["p"][:4]; wrap = lambda a: (a + np.pi) % (2 * np.pi) - np.pi
up = [x[0] + wrap(-x[0]), x[1] + wrap(np.pi - x[1]), 0.0, 0.0]
straight = np.r_[np.linspace(x, up, N + 1).ravel(), np.zeros(len(tq))]
Xr = C.rollout(x, tq); sim = np.r_[Xr.ravel(), tq]
X0 = C.rollout(x, np.zeros(len(tq))); free = np.r_[X0.ravel(), np.zeros(len(tq))]
cold = C.cold | dict(max_iter=3000)
line("the first solve's procedure: straight line to upright, torque 0", C.solve(cold, dict(x0=straight)))
line("simulated from the state met with the old torques, first solve's settings", C.solve(cold, dict(x0=sim)))
line("simulated with the old torques, warm settings, old multipliers", C.solve(C.warm | dict(max_iter=1000), dict(x0=sim, lam_g0=k["lam_g0"], lam_x0=k["lam_x0"])))
line("simulated with torque 0, first solve's settings", C.solve(cold, dict(x0=free)))
line("old plan shifted, first solve's settings, 10000 rounds", C.solve(C.cold | dict(max_iter=10000), dict(x0=k["x0"])))
