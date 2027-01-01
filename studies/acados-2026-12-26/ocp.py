"""Today's default OCP of the NMPC in acados: state z = (x, u_prev), 100 stages of 5 ms, 3 RK4 steps each."""
import os, sys
S = "/tmp/claude-1000/s/732038436774/scratchpad"; sys.path.insert(0, S + "/after")
import casadi as ca, numpy as np, config as c, control
from acados_template import AcadosModel, AcadosOcp, AcadosOcpSolver
C = c.NMPC; N = round(C["horizon"] / C["period"]); T = C["period"]; ROOT = S + "/ac/build"

def stage():
    """x, u, lam (SX), the state one stage later, its Jacobian and the Hessian of lam' F, by (x, u): sens.py, from the sensitivities of each RK4 evaluation"""
    text = open(S + "/sens.py").read(); text = text[text.index("import casadi"):text.index("F = control._over_a_period")]; space = {}
    exec(text, space); return [space[k] for k in ("x", "u", "lam", "X", "Sx", "H")]

def build(name, sqp=False, hessian="EXACT", regularize="MIRROR", cond=None, lm=0.0, custom=True, generate=True, **more):
    x, u, lam, X, Sx, H = stage(); before, ref = ca.SX.sym("u_prev"), ca.SX.sym("theta_ref"); pi = ca.vertcat(lam, ca.SX.sym("pi_u"))
    m = AcadosModel(); m.name = name; m.x, m.u, m.p, m.pi = ca.vertcat(x, before), u, ref, pi
    m.disc_dyn_expr = ca.vertcat(X, u); order = [4, 0, 1, 2, 3]                                    # (x, u) -> (u, x)
    if custom:
        J = ca.SX(5, 6); J[:4, :5] = ca.densify(Sx)[:, order]; J[4, 0] = 1; m.disc_dyn_custom_jac_ux_expr = ca.cse(ca.densify(J))
        W = ca.SX(6, 6); W[:5, :5] = ca.densify(H)[order, order]; m.disc_dyn_custom_hess_ux_expr = ca.cse(ca.densify(W))
    P, _ = control._terminal(T, C["substeps"], C["friction_arm"], C["friction_pend"], (C["q_arm"], C["q_pendulum"], C["q_arm_rate"], C["q_pendulum_rate"]), C["r"], C["r_change"], C["u_min"], C["u_max"], C["rate"], False)
    off = x[0] - ref; beta = C["terminal"]["weight"]; assert C["q_pendulum_rate"] == C["q_arm_rate"] == 0
    # 2 (1 + cos a) = sin(a)^2 + (1 + cos a)^2 and 2 (1 - cos t) = sin(t)^2 + (1 - cos t)^2; acados takes half of y' W y, the stages' times T
    m.cost_y_expr = ca.vertcat(ca.sin(x[1]), 1 + ca.cos(x[1]), ca.sin(off), 1 - ca.cos(off), u, u - before)
    m.cost_y_expr_e = ca.vertcat(ca.sin(off), -ca.sin(x[1]), x[2], x[3], before, 1 - ca.cos(off), 1 + ca.cos(x[1]))
    o = AcadosOcp(); o.model = m; o.solver_options.N_horizon = N; o.solver_options.tf = N * T
    o.cost.cost_type = o.cost.cost_type_e = "NONLINEAR_LS"; o.cost.W = 2 * np.diag([C["q_pendulum"]] * 2 + [C["q_arm"]] * 2 + [C["r"], C["r_change"]])
    We = np.zeros((7, 7)); We[:5, :5] = P; We[5, 5], We[6, 6] = P[0, 0], P[1, 1]; o.cost.W_e = 2 * beta * We; o.cost.yref, o.cost.yref_e = np.zeros(6), np.zeros(7)
    o.constraints.lbu, o.constraints.ubu, o.constraints.idxbu = np.array([C["u_min"]]), np.array([C["u_max"]]), np.array([0]); o.constraints.x0 = np.zeros(5); o.parameter_values = np.zeros(1)
    q = o.solver_options; q.integrator_type = "DISCRETE"; q.hessian_approx = hessian; q.regularize_method = regularize if hessian == "EXACT" else "NO_REGULARIZE"; q.levenberg_marquardt = lm
    q.nlp_solver_type = "SQP" if sqp else "SQP_RTI"; q.qp_solver = "PARTIAL_CONDENSING_HPIPM"; q.qp_solver_cond_N = cond or N; q.nlp_solver_max_iter = 200; q.tol = 1e-7; q.qp_solver_iter_max = 200
    for key, value in more.items(): setattr(q, key, value)
    folder = f"{ROOT}/{name}"; os.makedirs(folder, exist_ok=True); o.code_export_directory = folder + "/c"
    return AcadosOcpSolver(o, json_file=folder + "/ocp.json", generate=generate, build=generate, verbose=False)
