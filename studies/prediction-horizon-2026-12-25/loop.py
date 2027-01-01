import sys, json, time, numpy as np
sys.path.insert(0, sys.argv[1]); import bench
bench.stamp = lambda t: None; bench.Record = lambda **k: type("R", (), k)
t0=time.time(); r = bench.run(bench.Config(**json.loads(sys.argv[3])))
dev=np.abs(np.rad2deg(r.x[:,1]%(2*np.pi))-180); it=np.array(r.solve_iterations)
print(f"{sys.argv[1][2:]:6s} {sys.argv[2]:3s} ended {r.t[-1]:.3f} s | from upright {dev[-1]:6.1f} | arm {np.rad2deg(r.x[-1,0]):6.0f} deg | iters after first {it[1:].sum():6.0f} max {it[1:].max():4.0f} | first J {r.solve_cost[0]:.1f} | {[f for f in r.failed_checks][:1]} | {time.time()-t0:.0f} s", flush=True)
