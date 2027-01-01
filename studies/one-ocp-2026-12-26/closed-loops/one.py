"""One closed-loop simulation with the project's code in `root`, the controller seeing the true state unless told
otherwise. usage: one.py root out key=value ...  Saves t, x, u and the per-OCP records."""
import sys, gc, json, pickle; root, out = sys.argv[1:3]; sys.path.insert(0, root)
import numpy as np, bench, config as c; bench.stamp = lambda s: None
more = {k: (None if v == "none" else json.loads(v) if v[0] in "0123456789.-" or v in ("true", "false") else v) for k, v in (w.split("=") for w in sys.argv[3:])}
cfg = bench.Config(**dict(controller="NMPC", sees="truth") | more)
try:
    gc.collect(); gc.freeze(); gc.disable(); r = bench.run(cfg)
    pickle.dump(dict(t=r.t, x=r.x, u=r.u, wall=r.solve_time, it=r.solve_iterations, cost=r.solve_cost, numbers=dict(r.numbers), failed=list(r.failed_checks)), open(out, "wb"))
except ValueError as e:
    pickle.dump(dict(refused=str(e)), open(out, "wb"))
