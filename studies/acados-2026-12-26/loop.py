"""Closed loop with the NMPC's OCP solved by a version of acados or by IPOPT. usage: loop.py build version | loop.py run version case repeat [tag]
The first OCP is IPOPT's, from the straight line, for every version."""
import json, pickle, time; from ocp import *
import bench; bench.stamp = lambda s: None
E, G = dict(cond=10, regularize="PROJECT"), dict(cond=10, hessian="GAUSS_NEWTON")
VERSIONS = dict(ipopt=None, sqp=E | dict(sqp=True, nlp_solver_max_iter=1000), rti_mirror=E | dict(regularize="MIRROR"), rti_project=E, rti_gn=G, as_rti_1=E, as_rti_2=E, as_rti_gn_1=G, as_rti_gn_2=G)
INNER = dict(as_rti_1=1, as_rti_2=2, as_rti_gn_1=1, as_rti_gn_2=2); SAME = dict(as_rti_1="rti_project", as_rti_2="rti_project", as_rti_gn_1="rti_gn", as_rti_gn_2="rti_gn")
CASES = dict(swing=dict(duration=10.0), step=dict(duration=10.0, theta_ref=45.0, theta_ref_time=5.0), tap=dict(duration=7.0, tap_size=0.02, tap_time=5.0, tap_length=0.02), long=dict(duration=5.0, l_pend=1.3 * c.PLANT["l_pend"]))
shift = lambda a: np.concatenate([a[1:], a[-1:]])

def acados_controller(cfg, version):
    s = build(SAME.get(version, version), generate=False, **VERSIONS[SAME.get(version, version)]); sqp, inner = version == "sqp", INNER.get(version, 0)
    kept, plain = [], control._shifted; control._shifted = lambda v, *a: (kept.append(np.array(v)), plain(v, *a))[1]; first = bench_controller(cfg); reference = bench._reference(cfg)
    hold, m = round(T / c.DT), 4 * N + 4; q = dict(calls=0, u=0.0, ready=False); failures, solves, more = [], [], []
    def x0_is(z): s.set(0, "lbx", z); s.set(0, "ubx", z)
    def shifted():
        X, U, L, B = s.get_flat("x").reshape(-1, 5), s.get_flat("u"), s.get_flat("pi").reshape(-1, 5), s.get_flat("lam"); b = B[12:].reshape(-1, 2); b = np.r_[[[B[0], B[6]]], b]
        X, U, L, b = shift(X), shift(U), shift(L), shift(b); X[-1, 4] = U[-1]; lam = np.zeros(12); lam[[0, 6]] = b[0]
        s.set_flat("x", X.ravel()); s.set_flat("u", U); s.set_flat("pi", L.ravel()); s.set_flat("lam", np.r_[lam, b[1:].ravel()]); return X[0]
    def failed(t, st): failures.append(f"acados stopped at t = {t:.3f} s: status {st}"); q["u"] = np.nan; return np.nan
    def prepare(t):
        z = shifted(); x0_is(z)                                     # the state the last plan predicts for the next sampling instant
        for _ in range(inner): s.options_set("rti_phase", 0); s.solve()
        s.options_set("rti_phase", 1); s.solve()
    def controller(t, x):
        q["calls"] += 1
        if (q["calls"] - 1) % hold or failures: return q["u"]
        ref = reference(t); z = np.r_[x[:4], q["u"]]
        if not q["ready"]:
            u = first(t, x); w, g, b = kept; X, U, L, bu = w[:m].reshape(-1, 4), w[m:], g.reshape(-1, 4), b[m:]; dU = np.diff(np.r_[0, U]); s.set_flat("p", np.full(N + 1, ref))
            s.set_flat("x", np.c_[X, np.r_[0, U]].ravel()); s.set_flat("u", U); s.set_flat("pi", np.c_[-L[1:], np.r_[-2 * T * C["r_change"] * dU[1:], 0]].ravel()); lam = np.zeros(12); lam[0], lam[6] = max(-bu[0], 0), max(bu[0], 0)
            s.set_flat("lam", np.r_[lam, np.c_[np.maximum(-bu[1:], 0), np.maximum(bu[1:], 0)].ravel()]); q["ready"] = True; q["u"] = u; solves.append((t, *first.solves[0][1:])); more.append((0, 0, 0))
            if not sqp: prepare(t)
            return u
        t0, c0 = time.perf_counter(), time.thread_time(); s.set_flat("p", np.full(N + 1, ref))
        if sqp: shifted(); x0_is(z); st = s.solve(); n, fed = int(s.get_stats("sqp_iter")), 0
        else: x0_is(z); s.options_set("rti_phase", 2); st = s.solve(); n = 1 + inner; fed = time.perf_counter() - t0
        u = float(s.get(0, "u")[0]); J = 0.0
        if st == 0 and not sqp: prepare(t)
        solves.append((t, time.perf_counter() - t0, n, J)); more.append((time.thread_time() - c0, fed, st))
        if st: return failed(t, st)
        q["u"] = u; return u
    controller.failures, controller.solves, controller.more = failures, solves, more; return controller

bench_controller = bench._controller
if __name__ == "__main__":
    mode, version = sys.argv[1:3]
    if mode == "build": build(version, **VERSIONS[version]); sys.exit()
    case, repeat = sys.argv[3], int(sys.argv[4]); tag = sys.argv[5] if len(sys.argv) > 5 else "run"; cfg = bench.Config(controller="NMPC", sees="EKF", **CASES[case] | (dict(duration=7.0) if tag.startswith("time") else {}), alpha0=float(np.rad2deg(c.RUN["x0"][1] + 1e-6 * repeat))); made = []
    def make(cfg):
        if version != "ipopt": made.append(acados_controller(cfg, version)); return made[0]
        from casadi import nlpsol; k = bench_controller(cfg); made.append(k); k.more = []; seen = [0]
        def timed(t, x):
            c0 = time.thread_time(); u = k(t, x)
            if len(k.solves) > seen[0]: seen[0] = len(k.solves); k.more.append((time.thread_time() - c0, 0, 0))
            return u
        timed.failures, timed.solves = k.failures, k.solves; return timed
    import gc; gc.collect(); gc.freeze(); gc.disable() if "gc" not in tag else None
    bench._controller = make; r = bench.run(cfg); k = made[0]; n = len(r.u); u = r.u; x = r.x[:n]; at = np.arange(0, n, 5); ref = np.array([bench._reference(cfg)(t) for t in r.t[at]]); du = np.diff(np.r_[0, u[at]])
    J = T * np.cumsum(C["q_pendulum"] * 2 * (1 + np.cos(x[at, 1])) + C["q_arm"] * 2 * (1 - np.cos(x[at, 0] - ref)) + C["r"] * u[at]**2 + C["r_change"] * du**2)
    out = dict(version=version, case=case, repeat=repeat, J=J, at=r.t[at], t=r.t, x=r.x, u=r.u, wall=1e3 * r.solve_time, more=np.array(k.more), it=r.solve_iterations, numbers=dict(r.numbers), failed=r.failed_checks)
    pickle.dump(out, open(f"{S}/ac/runs/{tag}_{version}_{case}_{repeat}.pkl", "wb")); w, cpu = out["wall"][1:], 1e3 * out["more"][1:, 0]
    print(f"{version:12s} {case:6s} {repeat}: J {J[-1]:8.3f}, upright for good {r.numbers.get('upright_for_good', np.nan):.3f} s, arm {r.numbers['arm_swing']:.1f} deg; OCP elapsed mean {w.mean():.2f} largest {w.max():.1f}, CPU mean {cpu.mean():.2f} largest {cpu.max():.1f} ms, over 5: {np.mean(w > 5) * 100:.1f} / {np.mean(cpu > 5) * 100:.1f} %; it {out['it'][1:].mean():.1f} max {out['it'][1:].max():.0f}; {str(r.failed_checks)[:110]}")
