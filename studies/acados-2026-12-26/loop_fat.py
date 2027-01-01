"""Closed loop with the default NMPC's OCP solved by fatrop or by IPOPT (the branch's code). usage: loop_fat.py build|run S variant duration sees"""
import json, pickle, subprocess, sys, time
mode, S, variant, duration, sees = sys.argv[1:6]; sys.path[:0] = [S + "/after", S]
import casadi as ca, numpy as np, bench, control, config as c, fat, stagewise
bench.stamp = lambda s: None
opt = json.loads(sys.argv[6]) if len(sys.argv) > 6 else {}
flags = (["-O3", "-march=native"] if "native" in variant else ["-O2"]) + ["-fopenmp"] * ("omp" in variant)
run = subprocess.run; subprocess.run = lambda cmd, **k: run(cmd[:1] + flags + cmd[2:] if cmd[0] == "gcc" else cmd, **k)
if "omp" in variant:
    fmap = ca.Function.map; ca.Function.map = lambda self, n, *a: fmap(self, n, *(a or ("openmp",)))

def fatrop_controller():
    n, nlp, opts = fat.ocp(expand="calls" not in variant); auto = ca.nlpsol("nlp", "fatrop", nlp, opts)
    if "stage" in variant:
        base = 6 * np.arange(n)[:, None]; rows = np.r_[0, 10 + 5 * np.arange(n - 1)][:, None]
        auto = ca.nlpsol("nlp", "fatrop", nlp, opts | stagewise.options(S, nlp, base + [0, 1, 2, 3, 5], rows + np.arange(4), auto))
    lib = control._compiled(auto)
    make = lambda name, **o: ca.nlpsol(name, "fatrop", lib, opts | {"print_time": False, "fatrop": {"print_level": 0, "tol": 1e-7, "max_iter": 3000} | o})
    cold, warm = make("cold"), make("warm", **opt)
    hi = np.r_[np.tile([np.inf] * 5 + [c.MAX_TORQUE], n), [np.inf] * 5]
    hold, state = round(c.NMPC["period"] / c.DT), dict(w=None, u=0.0, calls=0)
    failures, solves = [], []
    def controller(t, x):
        state["calls"] += 1
        if (state["calls"] - 1) % hold or failures: return state["u"]
        z = np.r_[x[:4], state["u"]]; p = np.r_[z, np.zeros(n + 1)]
        if state["w"] is None:
            aim = [0.0, control._aim(x[1], np.pi, -np.inf, np.inf), 0, 0]; line = np.linspace(x[:4], aim, n + 1)
            w0 = np.r_[np.c_[line[:-1], np.zeros((n, 2))].ravel(), line[-1], 0]; solver = cold
        else:
            w = state["w"]; w0 = np.r_[w[6:6 * n], w[6 * n:], w[6 * n - 1], w[6 * n:]]; w0[6 * n - 2] = w[6 * n - 1]; solver = warm
        t0 = time.perf_counter(); sol = solver(x0=w0, p=p, lbx=-hi, ubx=hi, lbg=0, ubg=0); took = time.perf_counter() - t0; st = solver.stats(); stats.append(st)
        solves.append((t, took, st["iter_count"], float(sol["f"])))
        if not st["success"]: failures.append(f"fatrop did not converge at t = {t:.3f} s: {st.get('return_status')}"); state["u"] = np.nan; return np.nan
        state["w"] = np.asarray(sol["x"]).ravel(); state["u"] = float(state["w"][5]); return state["u"]
    controller.failures, controller.solves = failures, solves
    return controller

stats = []
if variant.startswith("ipopt") and "stage" in variant:
    made = ca.nlpsol
    def nlpsol(name, plugin, nlp, *o):
        s0 = made(name, plugin, nlp, *o)
        if name != "nlp": return s0
        k = np.arange(100)[:, None]; return made(name, plugin, nlp, stagewise.options(S, nlp, np.c_[4 * k + np.arange(4), 404 + k], 4 + 4 * k + np.arange(4), s0))
    ca.nlpsol = nlpsol
cfg = bench.Config(controller="NMPC", sees=sees, duration=float(duration))
if variant.startswith("fatrop"): bench._controller = lambda cfg: fatrop_controller()
t = time.perf_counter()
if mode == "build": bench._controller(cfg); import resource; print(f"{variant}: gcc peak {resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 1024:.0f} MB, built in {time.perf_counter() - t:.0f} s"); sys.exit()
r = bench.run(cfg); whole = time.perf_counter() - t; ms = 1e3 * r.solve_time; it = r.solve_iterations
if stats:
    later = stats[1:]; split = {k[11:]: 1e3 * np.mean([q.get(k, 0) for q in later]) for k in later[0] if k.startswith("t_wall_nlp_") }
    print("   after the first OCP, ms an OCP:", {k: round(v, 2) for k, v in split.items() if v > 0.005}, "all", round(ms[1:].mean(), 2))
key = f"{S}/base_{duration}_{sees}.pkl"
if variant == "ipopt": pickle.dump((r.u, r.x, r.solve_cost), open(key, "wb"))
u0, x0, J0 = pickle.load(open(key, "rb")); m = min(len(r.u), len(u0)); mj = min(len(J0), len(r.solve_cost))
print(f"{variant:14s} {str(opt)[:60]:60s} OCP mean {ms.mean():5.2f}, median {np.median(ms):5.2f}, first {ms[0]:4.0f}, largest after it {ms[1:].max():5.1f} ms; under 5 ms {100 * np.mean(ms < 5):3.0f} %; iterations {it.mean():.1f} (first {it[0]:.0f}, largest after {it[1:].max():.0f}); "
      f"against IPOPT: |du| {np.abs(r.u[:m] - u0[:m]).max():.0e} N m, |d angle| {np.rad2deg(np.abs(r.x[:m, :2] - x0[:m, :2]).max()):.0e} deg, J {np.abs(r.solve_cost[:mj] / J0[:mj] - 1).max():.0e}; {r.failed_checks}")
