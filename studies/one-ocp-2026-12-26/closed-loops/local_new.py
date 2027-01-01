import sys, pickle, os; sys.path.insert(0, "/home/dsous/code/learning/toys/Furuta Pendulum")
import numpy as np, casadi as ca, config as c, ocp
n, free = 100, 20
P = ocp.problem(**{k: v for k, v in (c.NMPC | dict(control_horizon=0.1)).items() if k not in ("solver", "options", "preview")})
p = P.pack(state=np.zeros(4), previous_input=0.0, references=np.zeros(n + 1))
G = ca.Function("G", [P.w, P.p], [P.g])
def violation(w):
    g = np.asarray(G(w, p)).ravel(); lo, hi = P.bounds(p)
    return max(np.max(P.g_low - g), np.max(g - P.g_high), np.max(lo - w), np.max(w - hi), 0.0)
if sys.argv[1] == "solve":
    w, s = ocp.ipopt(P, c.NMPC["options"])(p)
    print("new code, first OCP from hanging rest, control horizon 0.1 s:", s, "cost", P.value(w, p), "violation", violation(w))
    pickle.dump(dict(X=w[P.at["x"]][:, :4], U=w[P.at["u"]][:, 0], cost=P.value(w, p)), open("local_new.pkl", "wb"))
else:
    old = pickle.load(open("local_old.pkl", "rb")); X, U = old["X"], old["U"]
    u_all = np.r_[U, np.full(n - free, U[-1])]
    w = np.zeros(P.w.numel()); w[P.at["x"][:, :4]] = X; w[P.at["x"][:, 4]] = np.r_[0.0, u_all]; w[P.at["u"][:, 0]] = U
    print(f"today's plan put into the new OCP: cost {P.value(w, p):.9f} (today's code gave {old['cost']:.9f}), largest constraint violation {violation(w):.1e}")
    for qp, qpo in (("hpipm", c.NMPC["options"]["qp_options"]), ("qpoases", dict(printLevel="none"))):
        new, s = ocp.sqp_step(P, c.NMPC["options"] | dict(qp=qp, qp_options=qpo))(w, p)
        print(f"   one SQP step from it ({qp}): moves the inputs by at most {np.abs(new - w)[P.at['u']].max():.1e} N m, the states by {np.abs(new - w)[P.at['x']].max():.1e}; {s['status']}")
    best, s = ocp.ipopt(P, c.NMPC["options"] | dict(ipopt=c.NMPC["options"]["ipopt"] | dict(warm_start_init_point="yes", mu_init=1e-8)))(p) if False else (None, None)
