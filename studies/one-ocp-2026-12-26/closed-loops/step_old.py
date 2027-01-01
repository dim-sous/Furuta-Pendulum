import sys, pickle; S = sys.argv[1]; sys.path.insert(0, S)
import numpy as np, config as c, control
n = 100; m = 4 * (n + 1); rng = np.random.default_rng(3)
lim = dict(u_min=-0.03, u_max=0.045)
model = c.NMPC["period"], c.NMPC["substeps"], c.NMPC["friction_arm"], c.NMPC["friction_pend"]
weights = (c.NMPC["q_arm"], c.NMPC["q_pendulum"], c.NMPC["q_arm_rate"], c.NMPC["q_pendulum_rate"])
P, _ = control._terminal(*model, weights, c.NMPC["r"], c.NMPC["r_change"], lim["u_min"], lim["u_max"], c.NMPC["rate"], False)
it = control._one_iteration(control._over_a_period(*model), n, c.NMPC["period"], weights, c.NMPC["r"], c.NMPC["r_change"], lim["u_min"], lim["u_max"], True)
out = []
for trial in range(6):
    x = np.array([rng.uniform(-1, 1), rng.uniform(0, 2 * np.pi), rng.uniform(-3, 3), rng.uniform(-6, 6)]); u_prev = rng.uniform(-0.03, 0.045)
    refs = rng.uniform(-0.5, 0.5) * np.ones(n + 1)
    X = np.linspace(x, [refs[-1], np.pi, 0, 0], n + 1) + 0.05 * rng.normal(size=(n + 1, 4)); X[0] = x
    U = np.clip(0.03 * rng.normal(size=n), -0.03, 0.045) if trial % 2 else np.where(rng.random(n) < 0.5, -0.03, 0.045)      # odd: inside; even: at the limits, chattering
    w = np.r_[X.ravel(), U]; p = np.r_[x, u_prev, refs, 1.0, P.ravel()]
    new, s = it(w, p)
    out.append(dict(x=x, u_prev=u_prev, refs=refs, X=X, U=U, X1=new[:m].reshape(n + 1, 4), U1=new[m:], ok=s["success"]))
pickle.dump(out, open("step_old.pkl", "wb")); print("today's code: steps taken, solved:", [o["ok"] for o in out])
