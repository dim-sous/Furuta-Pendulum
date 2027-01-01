"""rob.py <ctrl> <start> <view> <what> <factor> <nudge> [substeps]: 8 s, tap 5 mN m at 5 s, plant off by <factor>, one JSON line.
ctrl swing|pid|nmpc; start rest|170; view A true state, B nominal EKF, C EKF with the plant's true parameters, D = C and the NMPC's model too."""
import sys, json, time; sys.path.insert(0, "."); from plant import *; import control, estimator, run
ctrl, start, view, what, s, nudge = *sys.argv[1:5], float(sys.argv[5]), float(sys.argv[6]); c.RK4_SUBSTEPS = int(sys.argv[7]) if len(sys.argv) > 7 else 4
mod, fr, g = make(what, s); E = c.EKF; fa, fp = scale_fr(E["friction_arm"], fr), scale_fr(E["friction_pend"], fr); T = 8.0
def strong(m):       # the same model with the motor's torque multiplied by g
    def dynamics(*a, **k):
        f, P = m.dynamics(*a, **k); x, u, d = ca.SX.sym("x", 4), ca.SX.sym("u"), ca.SX.sym("d"); return ca.Function("f", [x, u, d], [f(x, g * u, d)]), ca.Function("P", [x, u, d], [P(x, g * u, d)])
    return types.SimpleNamespace(dynamics=dynamics, rk4_step=m.rk4_step, energy=m.energy, friction=m.friction)
if ctrl == "nmpc":
    n = dict(c.NMPC)
    if view == "D": control.model = strong(mod); n |= dict(friction_arm=fa, friction_pend=fp)
    ctl = control.nmpc(**n, dt=c.DT, length=view == "T"); control.model = model
else: ctl = control.pid(**c.PID_GAINS, dt=c.DT) if ctrl == "pid" else control.swing_up(c.PID_GAINS, **c.SWING_UP, dt=c.DT)
est = None
if view != "A":
    known = view in "CD"; estimator.model = mod if known else model
    e0 = estimator.ekf(fa if known else E["friction_arm"], fp if known else E["friction_pend"], E["Q_c"], E["R"], E["P0_std"], c.DT, c.RK4_SUBSTEPS, None, dict(std=.3, hold=np.deg2rad(20)) if view in "ST" else None)
    gk = g if known else 1.0; est = lambda y, u: e0(y, gk * u)
pl = strong(mod); real = pl.dynamics; pl.dynamics = lambda wf, friction_arm: real(wf, friction_arm, scale_fr(c.FRICTION_PEND, fr)); run.model = pl
x0 = [0, (0 if start == "rest" else np.deg2rad(170)) + nudge, 0, 0]; t0 = time.time()
t, x, u, mw, fl, d, tw, es = run.simulate(x0, T, ctl, True, c.DT, c.RK4_SUBSTEPS, lambda t: .005 if 5 <= t < 5.02 else 0., est, friction_arm=scale_fr(c.FRICTION_ARM, fr))
_, res, _ = run.energy_checks(x, mw, tw, fl); n = len(u); t = t[:n]; X = x[:n]; up = np.rad2deg(np.abs(X[:, 1] % (2 * np.pi) - np.pi)); th = np.rad2deg(np.abs((X[:, 0] + np.pi) % (2 * np.pi) - np.pi))
W = lambda a, b: (t >= a) & (t < b); mx = lambda v, w: round(float(np.max(v[w])), 3)
o = dict(ctrl=ctrl, start=start, view=view, what=what, s=s, nudge=nudge, sub=c.RK4_SUBSTEPS, finite=bool(np.isfinite(x).all()), pre=mx(up, W(4, 5)), tap=mx(up, W(5, 8)), last=mx(up, W(7, 8)), arm_pre=mx(th, W(4, 5)), arm_last=mx(th, W(7, 8)), first=round(float(t[np.argmax(up < 20)]) if (up < 20).any() else -1, 3), chat=round(float(1e3 * np.sqrt((np.diff(u[W(3, 5)])**2).mean())), 3), res=float(res), solver=len(getattr(ctl, "failures", [])), wall=round(time.time() - t0))
o["ok"] = bool(o["finite"] and o["pre"] < 5 and o["tap"] < 90 and o["last"] < 5)
if es:
    er = np.rad2deg(es["x_hat"][:, :4] - X)
    for nm, w in (("move", W(0, 1)), ("bal", W(3, 5)), ("tapw", W(5, 5.5))): o[nm] = [round(float(np.sqrt((er[w, j]**2).mean())), 3) for j in (1, 3, 2)]     # RMS error: alpha deg, alpha_dot, theta_dot deg/s
    o["bias"] = [round(float(er[W(3, 5), j].mean()), 3) for j in (1, 3, 2)]
if view in "ST":
    sh, sd = es["x_hat"][:, 4], np.sqrt(es["P"][:, 4, 4]); at = [.05, .1, .2, .3, .5, 1, 2, 4, 4.99, 5.5, 7.99]
    o["s_hat"] = {a: [round(float(sh[round(a / c.DT)]), 4), round(float(sd[round(a / c.DT)]), 5)] for a in at}
    in5 = np.abs(sh / (s if what == "length" else 1) - 1) < .05; o["in5"] = round(float(t[len(in5) - np.argmin(in5[::-1])]), 3) if not in5.all() and in5[-1] else (0.0 if in5.all() else None)   # within 5% from then on
    np.savez(f"H{view}_{ctrl}_{what}_{s}_{nudge}.npz", t=t, s_hat=sh, s_std=sd, x=X, u=u, x_hat=es["x_hat"])
print(json.dumps(o), flush=True)
