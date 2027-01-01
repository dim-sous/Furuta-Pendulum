"""Questions 5-8 on the two saved stuck solves: repaired starts, the three warm-start settings, continuation, IPOPT's options."""
import sys, numpy as np
from common import *
which = sys.argv[1]
for name in ("A", "B"):
    C = Case(f"{name}.pkl")
    best = pickle.load(open(f"{name}.cold.sol", "rb"))
    fbest = float(best["f"][0])
    warm = C.warm | dict(max_iter=300)
    g0 = {k: C.inp[k] for k in ("x0", "lam_g0", "lam_x0")}
    def line(tag, r):
        X = states(r["x"])
        same = "same optimum" if r["ok"] and abs(r["f"] - fbest) < 1e-3 * fbest else ("OTHER optimum" if r["ok"] else "")
        print(f"   {name} {tag:58s} {r['status']:28s} {r['it']:4d} rounds  cost {r['f']:8.3f}  end {dev(X)[-1]:7.1f} deg  {same}", flush=True)
    if which == "5":
        tq = C.inp["x0"][M:]; X0 = states(C.inp["x0"]).copy()
        # tail repaired: last state = model applied to the state before it with the last torque
        w = np.r_[X0.ravel(), tq]; g = C.fg(w)[1][4:M].reshape(N, 4)
        Xt = X0.copy(); Xt[-1] = X0[-1] - g[-1]
        f, gg = C.fg(np.r_[Xt.ravel(), tq]); print(f"   {name} tail repaired: model error now max {np.abs(gg[:M]).max():.3g} (the surprise in the state)")
        line("5 tail repaired, old multipliers, warm settings", C.solve(warm, g0 | dict(x0=np.r_[Xt.ravel(), tq])))
        Xr = C.rollout(C.p[:4], tq)
        f, gg = C.fg(np.r_[Xr.ravel(), tq]); print(f"   {name} simulated start: cost {f:.3f}, model error max {np.abs(gg[:M]).max():.3g}")
        line("5 all states simulated from the state met, old multipliers", C.solve(warm, g0 | dict(x0=np.r_[Xr.ravel(), tq])))
        line("5 simulated, multipliers zero, warm settings", C.solve(C.cold | dict(max_iter=300, warm_start_init_point="yes", mu_init=1e-8) | P9, dict(x0=np.r_[Xr.ravel(), tq])))
        line("5 simulated, multipliers zero, mu 0.1, 1e-9 inside", C.solve(C.cold | dict(max_iter=300, warm_start_init_point="yes", mu_init=0.1) | P9, dict(x0=np.r_[Xr.ravel(), tq])))
    if which == "6" and name == "B":
        for mu in (1e-8, 0.1):
            for push in (1e-9, 1e-2):
                for duals in ("old", "zero"):
                    o = C.cold | dict(max_iter=300, warm_start_init_point="yes", mu_init=mu) | {k: push for k in P9}
                    line(f"6 mu {mu:g}, inside by {push:g}, multipliers {duals}", C.solve(o, g0 if duals == "old" else dict(x0=g0["x0"])))
    if which == "7":
        for K in (1, 2, 3, 5, 11, 21):
            guess, its, log, ok = dict(g0), 0, [], True
            for j in range(1, K + 1):
                r = C.solve(warm, guess, p=C.p_pred + j / K * (C.p - C.p_pred))
                its += r["it"]; log.append(f"{r['it']}" + ("" if r["ok"] else "!")) 
                if not r["ok"]: ok = False; break
                guess = dict(x0=r["x"], lam_g0=r["lam_g"], lam_x0=r["lam_x"])
            X = states(r["x"])
            print(f"   {name} 7 continuation in {K:2d} equal steps: {'all converge' if ok else 'FAILS at step ' + str(j)}, {its} rounds in all, per step [{' '.join(log)}]"
                  + (f", cost {r['f']:.3f}, end {dev(X)[-1]:.1f} deg" + (" same optimum" if abs(r['f']-fbest) < 1e-3*fbest else " OTHER optimum") if ok else ""), flush=True)
    if which == "7b":       # the best cost along the way, in 21 steps
        guess = dict(g0); out = []
        for j in range(1, 22):
            r = C.solve(warm, guess, p=C.p_pred + j / 21 * (C.p - C.p_pred))
            if not r["ok"]: out.append("fail"); break
            out.append(f"{j/21:.2f}:{r['f']:.2f}/{dev(states(r['x']))[-1]:.0f}/{r['it']}")
            guess = dict(x0=r["x"], lam_g0=r["lam_g"], lam_x0=r["lam_x"])
        print(f"   {name} 7b fraction of the way : best cost / pendulum at end [deg] / rounds\n      " + "  ".join(out), flush=True)
    if which == "8":
        variants = [("line_search_method=penalty", dict(line_search_method="penalty")),
                    ("line_search_method=cg-penalty", dict(line_search_method="cg-penalty")),
                    ("accept_every_trial_step=yes", dict(accept_every_trial_step="yes")),
                    ("watchdog off", dict(watchdog_shortened_iter_trigger=0)),
                    ("start_with_resto=yes", dict(start_with_resto="yes")),
                    ("mu_strategy=adaptive", dict(mu_strategy="adaptive")),
                    ("alpha_for_y=full", dict(alpha_for_y="full")),
                    ("max_soc=0", dict(max_soc=0)),
                    ("nlp_scaling_method=none", dict(nlp_scaling_method="none")),
                    ("recalc_y=yes, recalc_y_feas_tol=1e3", dict(recalc_y="yes", recalc_y_feas_tol=1e3)),
                    ("soft restoration off", dict(soft_resto_pderror_reduction_factor=0.0)),
                    ("mu_strategy=adaptive, mu_oracle=probing", dict(mu_strategy="adaptive", mu_oracle="probing")),
                    ("corrector_type=affine", dict(corrector_type="affine")),
                    ]
        for tag, o in variants:
            try: line("8 " + tag, C.solve(warm | o, g0))
            except Exception as e: print(f"   {name} 8 {tag}: refused ({str(e)[:120]})", flush=True)
