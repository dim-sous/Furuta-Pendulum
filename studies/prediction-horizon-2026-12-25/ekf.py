"""Closed loop of f6cb4b1 through its own bench, output feedback through the EKF. argv: case horizon alpha0 [compile]"""
import sys, json, time, numpy as np
sys.path.insert(0, "../v_now"); import bench, control, config as c
case, H, a0 = sys.argv[1], float(sys.argv[2]), float(sys.argv[3])
more = {"N": {}, "B": dict(l_pend=.1677), "Afree": dict(ekf_length=True, l_pend=.15, nmpc_u_min=-.03, nmpc_u_max=.04, nmpc_rate=True, nmpc_rate_min=-.01, nmpc_rate_max=.008)}[case]
cfg = bench.Config(controller="NMPC", sees="EKF", duration=1.5, alpha0=a0, nmpc_horizon=H, **more); t0 = time.time()
if len(sys.argv) > 4: bench._controller(cfg); print("compiled", case, H, f"{time.time()-t0:.0f} s", flush=True); sys.exit()
bench.stamp = lambda t: None; bench.Record = lambda **k: type("R", (), k)
r = bench.run(cfg); d = np.abs(np.rad2deg(r.x[:, 1] % (2*np.pi)) - 180); it, J = np.array(r.solve_iterations), np.array(r.solve_cost)
hit = np.flatnonzero(d <= 2); out = np.flatnonzero(d > 2); rise = J - np.minimum.accumulate(J); ok = len(r.t) > 1500
res = dict(case=case, H=H, a0=a0, t_end=r.t[-1], first=r.t[hit[0]] if len(hit) else None, good=r.t[out[-1]+1] if ok and out[-1] < len(d)-1 else None,
    end=d[-1], last_half=d[r.t >= 1.2].max() if ok else None, arm=np.max(np.abs(np.rad2deg(r.x[:, 0]))), J0=J[0], rise=(rise/J[0])[:-1 if not ok else None].max(), it0=int(it[0]),
    it=int(it[1:].sum()), itmax=int(it[1:].max()), solves=len(it), fail=r.failed_checks, cpu=float(np.sum(r.solve_time)), wall=time.time()-t0)
np.savez(f"ekf/{case}_{H}_{a0:g}.npz", X=r.x, t=r.t, U=r.u, J=J, it=it, xh=r.x_hat); json.dump(res, open(f"ekf/{case}_{H}_{a0:g}.json", "w"), default=float)
print({k: (round(float(v), 3) if isinstance(v, (float, np.floating)) else v) for k, v in res.items()}, flush=True)
