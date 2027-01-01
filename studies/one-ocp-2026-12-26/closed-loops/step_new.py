import sys, pickle; sys.path.insert(0, "/home/dsous/code/learning/toys/Furuta Pendulum")
import numpy as np, config as c, ocp
n = 100
P = ocp.problem(**{k: v for k, v in (c.NMPC | dict(u_min=-0.03, u_max=0.045)).items() if k not in ("solver", "options", "preview")})
steps = {"HPIPM": ocp.sqp_step(P, c.NMPC["options"]), "qpOASES": ocp.sqp_step(P, c.NMPC["options"] | dict(qp="qpoases", qp_options=dict(printLevel="none")))}
for i, o in enumerate(pickle.load(open("step_old.pkl", "rb"))):
    p = P.pack(state=o["x"], previous_input=o["u_prev"], references=o["refs"])
    w = np.zeros(P.w.numel()); w[P.at["x"][:, :4]] = o["X"]; w[P.at["x"][:, 4]] = np.r_[o["u_prev"], o["U"]]; w[P.at["u"][:, 0]] = o["U"]
    line = f"plan {i + 1} ({'inputs at their limits, alternating at random' if i % 2 == 0 else 'inputs inside their limits'}): today's step moves the inputs by up to {1e3 * np.abs(o['U1'] - o['U']).max():.1f} mN m;"
    for name, step in steps.items():
        new, s = step(w, p)
        line += f" new with {name}: inputs apart {np.abs(new[P.at['u'][:, 0]] - o['U1']).max():.1e} N m, states apart {np.abs(new[P.at['x'][:, :4]] - o['X1']).max():.1e} ({s['status']});"
    print(line)
