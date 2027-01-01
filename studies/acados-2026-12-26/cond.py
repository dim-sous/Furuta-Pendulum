"""one SQP iteration on recorded OCPs, by the QP solver's condensing. usage: cond.py build|run label '{options}'"""
import json, time; from ocp import *; mode, label, opt = sys.argv[1], sys.argv[2], json.loads(sys.argv[3]); s = build("cond_" + label, sqp=False, generate=mode == "build", **opt)
if mode == "build": sys.exit()
d = np.load(S + "/ac/ipopt.npz"); W, G = d["w"], d["lam_g"]; m = 4 * N + 4; t = []
for k in list(range(1, 200)) * 2 + list(range(200, 600)):
    X, U, L = W[k - 1][:m].reshape(-1, 4), W[k - 1][m:], G[k - 1].reshape(-1, 4); s.set(0, "lbx", np.r_[W[k][:4], U[0]]); s.set(0, "ubx", np.r_[W[k][:4], U[0]]); up = np.r_[U, U[-1:]]
    s.set_flat("x", np.c_[np.r_[X[1:], X[-1:]], up].ravel()); s.set_flat("u", np.r_[U[1:], U[-1:]]); s.set_flat("pi", np.c_[-np.r_[L[2:], L[-1:]], np.zeros(N)].ravel())
    t0 = time.perf_counter(); st = s.solve(); wall = time.perf_counter() - t0; t.append([wall, s.get_stats("time_lin"), s.get_stats("time_reg"), s.get_stats("time_qp"), st, np.sum(s.get_stats("qp_iter"))])
t = np.array(t); a = 1e3 * t[:, :4]; print(f"{label:22s} one iteration: mean {a[:, 0].mean():.2f}, median {np.median(a[:, 0]):.2f}, 99 % below {np.quantile(a[:, 0], .99):.2f}, largest {a[:, 0].max():.2f} ms; mean of linearize {a[:, 1].mean():.2f}, regularize {a[:, 2].mean():.2f}, QP {a[:, 3].mean():.2f}; QP iterations {t[:, 5].mean():.1f}, failed {np.sum(t[:, 4] != 0):.0f}")
