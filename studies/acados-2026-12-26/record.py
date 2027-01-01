"""IPOPT's solution of every OCP of a closed loop, as the branch computes it (default, EKF): x_0 .. x_N, u, multipliers"""
import sys; from ocp import S, np, control
import bench; bench.stamp = lambda s: None; kept, plain = [], control._shifted
control._shifted = lambda v, *a: (kept.append(np.array(v)), plain(v, *a))[1]
r = bench.run(bench.Config(controller="NMPC", sees="EKF", duration=float(sys.argv[1])))
w, g, b = (np.array(kept[i::3]) for i in range(3)); np.savez(S + "/ac/ipopt.npz", w=w, lam_g=g, lam_x=b, J=r.solve_cost, it=r.solve_iterations); print(w.shape, r.failed_checks)
