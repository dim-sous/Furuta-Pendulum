"""Put one deliberate mistake at a time into a copy of ocp.py and run tests/test_nmpc.py on it. A mistake in `problem`
must fail the test against the maths page; one in a solver must fail the SQP step's test."""
import os, shutil, subprocess, sys
root, here = os.environ["ROOT"], os.path.dirname(os.path.abspath(__file__))
source = open(f"{root}/ocp.py").read()
M = {  # name: (old, new)
 # ---- in problem
 "P1 pendulum term's sign": ("(q_pendulum, ca.sin(x[1])), (q_pendulum, 1 + ca.cos(x[1])),", "(q_pendulum, ca.sin(x[1])), (q_pendulum, 1 - ca.cos(x[1])),"),
 "P2 arm term without its reference": ("    off = x[0] - ref\n    terms =", "    off = x[0]\n    terms ="),
 "P3 rate weights swapped": ("(q_arm_rate, x[2]),\n             (q_pendulum_rate, x[3]),", "(q_pendulum_rate, x[2]),\n             (q_arm_rate, x[3]),"),
 "P4 change taken from the wrong input": ("(r_change, u - x[4])]", "(r_change, u + x[4])]"),
 "P5 stage cost without the sampling time": ("            2 * period * np.array([weight for weight, _ in kept]))", "            2 * np.array([weight for weight, _ in kept]))"),
 "P6 reference one stage late": ("y_stage.map(n)(X[:, :n], U, refs[:n])", "y_stage.map(n)(X[:, :n], U, refs[1:])"),
 "P7 terminal weight not applied": ("W.append(ca.DM(2 * terminal[\"weight\"] * V))", "W.append(ca.DM(2 * V))"),
 "P8 terminal cost at the first reference": ("ending = s_end(X[:, n], refs[n])", "ending = s_end(X[:, n], refs[0])"),
 "P9 slack's linear price without the sampling time": ("q[at[\"e\"]] = period * soft[\"linear\"]", "q[at[\"e\"]] = soft[\"linear\"]"),
 "P10 slack's quadratic price halved": ("np.full(slack.numel(), 2 * period * soft[\"quadratic\"])", "np.full(slack.numel(), period * soft[\"quadratic\"])"),
 "P11 held input is the last chosen one's neighbour": ("U = ca.horzcat(chosen, X[4, free:n])", "U = ca.horzcat(chosen, X[4, free - 1:n - 1])"),
 "P12 disturbance fades from the step's start": ("fading = np.exp(-(np.arange(substeps * n) + 0.5) * period / substeps / push_tau)", "fading = np.exp(-np.arange(substeps * n) * period / substeps / push_tau)"),
 "P13 disturbance's steps laid out the wrong way": ("ca.DM(fading.reshape(n, substeps).T)", "ca.DM(fading.reshape(substeps, n))"),
 "P14 rate limit against the wrong stage": ("(stage < free, chosen - X[4, :free], rate[\"min\"], rate[\"max\"])", "(stage < free, chosen - X[4, 1:free + 1], rate[\"min\"], rate[\"max\"])"),
 "P15 rate limits swapped": ("chosen - X[4, :free], rate[\"min\"], rate[\"max\"])", "chosen - X[4, :free], -rate[\"max\"], -rate[\"min\"])"),
 "P16 soft limits' sides swapped": ("np.r_[lowest[loose], -none], np.r_[none, highest[loose]])", "np.r_[-none, lowest[loose]], np.r_[highest[loose], none])"),
 "P17 soft limits from stage 0": ("ca.vertcat(X[loose, 1:] + slack, X[loose, 1:] - slack)", "ca.vertcat(X[loose, :n] + slack, X[loose, :n] - slack)"),
 "P18 terminal level squared wrongly": ("return P, min((b / np.linalg.norm(np.linalg.solve(root, a[0, seen])))**2 for a, b in limits)", "return P, min(b / np.linalg.norm(np.linalg.solve(root, a[0, seen])) for a, b in limits)"),
 "P19 rate's part of the level forgotten": ("limits = [(K, min(-u_min, u_max))] + [(K + last, min(-rate[\"min\"], rate[\"max\"]))] * rate[\"on\"]", "limits = [(K, min(-u_min, u_max))]"),
 "P20 input limit's larger side": ("limits = [(K, min(-u_min, u_max))]", "limits = [(K, max(-u_min, u_max))]"),
 "P21 LQR with the full friction law": ("viscous = [law | dict(coulomb=0.0, breakaway=0.0) for law in (friction_arm, friction_pend)]", "viscous = [friction_arm, friction_pend]"),
 "P22 LQR's cross term dropped": ("Q, S, R = curvature[:5, :5] / 2, curvature[:5, 5:] / 2, curvature[5:, 5:] / 2", "Q, S, R = curvature[:5, :5] / 2, 0 * curvature[:5, 5:], curvature[5:, 5:] / 2"),
 "P23 cost to go without its added terms": ("return ca.Function(\"s\", [x, ref], [s]), block_diag(P, P[0, 0], P[1, 1])", "return ca.Function(\"s\", [x, ref], [s]), block_diag(P, 0.0, 0.0)"),
 "P24 cost to go's sine without its sign": ("s = ca.vertcat(ca.sin(off), -ca.sin(x[1]), x[2:], 1 - ca.cos(off), 1 + ca.cos(x[1]))", "s = ca.vertcat(ca.sin(off), ca.sin(x[1]), x[2:], 1 - ca.cos(off), 1 + ca.cos(x[1]))"),
 "P25 input's upper limit on the lower side": ("low[at[\"u\"]], high[at[\"u\"]] = u_min, u_max", "low[at[\"u\"]], high[at[\"u\"]] = -u_max, u_max"),
 "P26 hard limits also on x_0": ("low[at[\"x\"][1:, :2]], high[at[\"x\"][1:, :2]] = lowest, highest", "low[at[\"x\"][:, :2]], high[at[\"x\"][:, :2]] = lowest, highest"),
 "P27 slacks may be negative": ("    low[at[\"e\"]] = 0.0\n", "    low[at[\"e\"]] = -1.0\n"),
 "P28 the previous input not given": ("lower[at[\"x\"][0]] = upper[at[\"x\"][0]] = np.r_[p[parameters[\"state\"]], p[parameters[\"previous_input\"]]]", "lower[at[\"x\"][0, :4]] = upper[at[\"x\"][0, :4]] = p[parameters[\"state\"]]"),
 "P29 one substep fewer": ("    for j in range(substeps):\n        x_end = rk4(x_end, um, *(d[j] for d in dm), *sm)", "    for j in range(substeps - 1):\n        x_end = rk4(x_end, um, *(d[j] for d in dm), *sm)"),
 "P30 length factor not passed": ("more.append(ca.repmat(given[\"length\"], 1, n))", "more.append(ca.repmat(ca.MX(1.0), 1, n))"),
 "P31 dynamics row of the carried input dropped": ("reached = ca.vertcat(F.map(n)(X[:4, :n], U, *more), U)", "reached = ca.vertcat(F.map(n)(X[:4, :n], U, *more), X[4, 1:])"),
 "P32 terminal constraint on the weighted cost": ("constraints[\"terminal\"] = (stage == n, ca.bilin(ca.DM(V), ending, ending), -np.inf, level)", "constraints[\"terminal\"] = (stage == n, terminal[\"weight\"] * ca.bilin(ca.DM(V), ending, ending), -np.inf, level)"),
 # ---- in the solvers
 "S1 QP's gradient without the slacks' price": ("[J.T @ ocp.W @ J, J.T @ ocp.W @ ocp.y + ocp.q,", "[J.T @ ocp.W @ J, J.T @ ocp.W @ ocp.y,"),
 "S2 QP's gradient halved": ("[J.T @ ocp.W @ J, J.T @ ocp.W @ ocp.y + ocp.q,", "[J.T @ ocp.W @ J, J.T @ ocp.W @ ocp.y / 2 + ocp.q,"),
 "S3 constraints not moved to the plan": ("lba=ocp.g_low - g, uba=ocp.g_high - g,", "lba=ocp.g_low, uba=ocp.g_high,"),
 "S4 limits not moved to the plan": ("lbx=low - w, ubx=high - w)", "lbx=low, ubx=high)"),
 "S5 half a step": ("return w + np.asarray(dw).ravel(), dict(", "return w + np.asarray(dw).ravel() / 2 + 1e-4, dict("),
 "X1 shift by two stages": ("moved[where[:-1]] = v[where[1:]]", "moved[where[:-2]] = v[where[2:]]"),
 "X2 shift the wrong way": ("moved[where[:-1]] = v[where[1:]]", "moved[where[1:]] = v[where[:-1]]"),
 "S6 Hessian halved (the end must not move)": ("[J.T @ ocp.W @ J, J.T @ ocp.W @ ocp.y + ocp.q,", "[J.T @ ocp.W @ J / 2, J.T @ ocp.W @ ocp.y + ocp.q,"),
}
only = sys.argv[1:]
def run(name):
    old, new = M[name]
    if source.count(old) != 1:
        return name, f"NOT APPLIED: the text occurs {source.count(old)} times"
    work = f"{here}/w{abs(hash(name))}"
    shutil.rmtree(work, ignore_errors=True); os.makedirs(f"{work}/tests")
    for f in ("config.py", "control.py", "model.py"):
        shutil.copy(f"{root}/{f}", work)
    shutil.copy(f"{root}/tests/test_nmpc.py", f"{work}/tests")
    open(f"{work}/ocp.py", "w").write(source.replace(old, new))
    out = subprocess.run([f"{root}/.venv/bin/python", "-m", "pytest", "-q", "-x", "--no-header", "-p", "no:cacheprovider", "tests/test_nmpc.py",
                          *(["-k", "maths_page"] if name[0] in "PX" else [])],
                         cwd=work, capture_output=True, text=True, env=os.environ | dict(OMP_NUM_THREADS="1", PYTHONPATH=work))
    failed = [line for line in out.stdout.splitlines() if line.startswith(("FAILED", "ERROR"))]
    shutil.rmtree(work, ignore_errors=True)
    return name, ("caught by " + failed[0].split("::")[1].split(" - ")[0][:95]) if failed else "NOT CAUGHT: " + out.stdout.strip().splitlines()[-1]
from concurrent.futures import ThreadPoolExecutor
with ThreadPoolExecutor(6) as pool:
    for name, verdict in pool.map(run, [n for n in M if not only or n.split()[0] in only]):
        print(f"{name:52s} {verdict}")
