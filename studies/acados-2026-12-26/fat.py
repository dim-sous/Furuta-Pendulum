"""The default NMPC's OCP for fatrop: the torque applied before is a fifth state, z = (x, u_{k-1}); variables and constraints
stage by stage. The same objective function and constraints as control.nmpc with its default settings."""
import casadi as ca, numpy as np
import control, config as c

def ocp(expand=True, sign=1):
    N = c.NMPC; n = round(N["horizon"] / N["period"]); h = N["period"]
    F1 = control._over_a_period(h, N["substeps"], N["friction_arm"], N["friction_pend"])
    P, _ = control._terminal(h, N["substeps"], N["friction_arm"], N["friction_pend"], (N["q_arm"], N["q_pendulum"], N["q_arm_rate"], N["q_pendulum_rate"]),
                             N["r"], N["r_change"], N["u_min"], N["u_max"], N["rate"], False)
    z, u, ref = ca.SX.sym("z", 5), ca.SX.sym("u"), ca.SX.sym("ref")
    x = z[:4]
    stage = ca.Function("stage", [z, u, ref], [h * (N["q_pendulum"] * 2 * (1 + ca.cos(x[1])) + N["q_arm"] * 2 * (1 - ca.cos(x[0] - ref)) + N["r"] * u**2 + N["r_change"] * (u - z[4])**2)])
    end = ca.Function("end", [z, ref], [N["terminal"]["weight"] * control._cost_to_go(P, x, z[4], ref)])
    step = ca.Function("step", [z, u], [ca.vertcat(F1(x, u), u)])
    if expand: step = step.expand()
    Z = [ca.MX.sym(f"z{k}", 5) for k in range(n + 1)]; U = [ca.MX.sym(f"u{k}") for k in range(n)]; p = ca.MX.sym("p", 5 + n + 1)
    Zn = step.map(n)(ca.horzcat(*Z[:-1]), ca.horzcat(*U)); parts = ca.horzsplit(Zn)
    f = ca.sum2(stage.map(n)(ca.horzcat(*Z[:-1]), ca.horzcat(*U), p[5:5 + n].T)) + end(Z[-1], p[5 + n])
    w, g = [], []
    for k in range(n):
        w += [Z[k], U[k]]; g.append(sign * (Z[k + 1] - parts[k]))
        if k == 0: g.append(Z[0] - p[:5])
    w.append(Z[n])
    return n, dict(x=ca.vertcat(*w), p=p, f=f, g=ca.vertcat(*g)), dict(structure_detection="manual", N=n, nx=[5] * (n + 1), nu=[1] * n + [0], ng=[5] + [0] * n)
