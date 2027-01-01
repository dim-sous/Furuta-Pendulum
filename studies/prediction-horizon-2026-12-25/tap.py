"""Taps on the balanced pendulum, NMPC + EKF on main's defaults. argv: horizon tap[mN m] alpha0 [compile]"""
import sys, json, time, numpy as np
sys.path.insert(0, "/home/user/Furuta-Pendulum"); import bench
H, size, a0 = float(sys.argv[1]), float(sys.argv[2]), float(sys.argv[3]); t0 = time.time()
cfg = bench.Config(controller="NMPC", sees="EKF", duration=6.0, alpha0=a0, nmpc_horizon=H, tap_size=size/1e3, tap_time=3.0)
if len(sys.argv) > 4: bench._controller(cfg); print("compiled", H, f"{time.time()-t0:.0f} s", flush=True); sys.exit()
bench.stamp = lambda t: None; bench.Record = lambda **k: type("R", (), k)
r = bench.run(cfg); d = np.abs(np.rad2deg(r.x[:, 1] % (2*np.pi)) - 180); th = np.rad2deg(r.x[:, 0]); it = np.array(r.solve_iterations)
q = (r.t[:len(r.u)] >= 2) & (r.t[:len(r.u)] < 3)
res = dict(H=H, tap=size, a0=a0, t_end=r.t[-1], fail=r.failed_checks, numbers=r.numbers, rms_u=np.sqrt(np.mean(r.u[q]**2)), before=d[(r.t >= 2) & (r.t < 3)].max(),
    dev=d[r.t >= 3].max(), end=d[-1], arm_end=th[-1], it_after=int(it[600:].sum()), itmax=int(it[600:].max()), it=int(it.sum()), wall=time.time()-t0)
np.savez(f"tap/{H}_{size:g}_{a0:g}.npz", X=r.x, t=r.t, U=r.u, it=it); json.dump(res, open(f"tap/{H}_{size:g}_{a0:g}.json", "w"), default=float)
print("done", H, size, a0, r.failed_checks, f"{res['wall']:.0f} s", flush=True)
