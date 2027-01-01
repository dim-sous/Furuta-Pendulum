"""RTI with the terminal constraint, now taken as any other constraint: closed loops against IPOPT's.
The four named records (terminal weight 0) are read from results/simulation; the two with the terminal weight 1 are made here."""
import sys, json; sys.path.insert(0, "/home/dsous/code/learning/toys/Furuta Pendulum")
import numpy as np, bench, config as c; bench.stamp = lambda s: None
N = c.NMPC; hold = round(N["period"] / c.DT)
def J(t, x, u):
    """The closed-loop objective: the stage cost at the true state, summed over the sampling instants, times the sampling time."""
    n = len(u); at = np.arange(0, n, hold); x, u = np.asarray(x)[at], np.asarray(u)[at]
    return N["period"] * np.sum(N["q_pendulum"] * 2 * (1 + np.cos(x[:, 1])) + N["q_arm"] * 2 * (1 - np.cos(x[:, 0])) + N["r"] * u**2 + N["r_change"] * np.diff(np.r_[0, u])**2)
def pair(name, a, b):
    n = min(len(a["u"]), len(b["u"])); xa, xb = np.asarray(a["x"])[:n], np.asarray(b["x"])[:n]
    Ja, Jb = J(a["t"], a["x"], a["u"]), J(b["t"], b["x"], b["u"])
    print(f"{name:44s} J IPOPT {Ja:9.4f}  RTI {Jb:9.4f}  RTI against IPOPT {100 * (Jb / Ja - 1):+.3f} % | angles apart at most {np.rad2deg(np.abs(xa[:, :2] - xb[:, :2]).max()):.3f} deg | samples {len(a['u'])}, {len(b['u'])} | failed {a['failed']}, {b['failed']}")
for name in ("terminal-set-170", "terminal-set-h0.6"):
    r = [json.load(open(f"results/simulation/one-ocp-{s}-{name}.json")) for s in ("ipopt", "rti")]
    pair(name + ", terminal weight 0", *[dict(t=q["t"], x=q["x"], u=q["u"], failed=int(q["numbers"]["failed_checks"])) for q in r])
for extra, label in ((dict(alpha0=170.0), "from 170 deg, terminal weight 1"), (dict(nmpc_horizon=0.6), "prediction horizon 0.6 s, terminal weight 1"),
                     (dict(alpha0=170.0, tap_size=0.02, tap_time=1.5), "from 170 deg, weight 1, disturbance 20 mN m")):
    out = []
    for s in ("IPOPT", "RTI"):
        r = bench.run(bench.Config(controller="NMPC", sees="EKF", duration=3.0, nmpc_terminal_set=True, nmpc_solver=s, **extra))
        out.append(dict(t=r.t, x=r.x, u=r.u, failed=[m[:70] for m in r.failed_checks]))
    pair(label, *out)
