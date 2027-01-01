"""Helpers over a saved case: the compiled problem, rollouts through its model, IPOPT with given options."""
import pickle
import numpy as np
import casadi as ca
N = 100
M = 4 * (N + 1)
P9 = dict(warm_start_bound_push=1e-9, warm_start_bound_frac=1e-9, warm_start_slack_bound_push=1e-9,
          warm_start_slack_bound_frac=1e-9, warm_start_mult_bound_push=1e-9)

class Case:
    def __init__(self, path):
        self.d = d = pickle.load(open(path, "rb"))
        self.lib = d["library"]["path"]
        self.nlp = ca.external("nlp", self.lib)
        self.cold, self.warm = dict(d["library"]["cold"]["ipopt"]), dict(d["library"]["warm"]["ipopt"])
        self.bad, self.prev = d["solves"][-1], d["solves"][-2]
        self.inp = self.bad["inputs"]
        self.bounds = {k: self.inp[k] for k in ("lbx", "ubx", "lbg", "ubg")}
        self.free = len(self.inp["x0"]) - M
        self.p = self.inp["p"]
        self.p_pred = self.p.copy()                    # the state the old plan predicted for this sample,
        self.p_pred[:4] = self.inp["x0"][:4]           # and the length factor of the sample before
        if len(self.p) > 5:
            self.p_pred[5] = self.prev["inputs"]["p"][5]

    def fg(self, w, p=None):
        f, g = self.nlp(w, self.p if p is None else p)
        return float(f), np.asarray(g).ravel()

    def rollout(self, x0, torques, p=None):
        """States of the model from x0 under the plan's torques (the free ones; the problem repeats the last)."""
        X = np.zeros((N + 1, 4))
        X[0] = x0
        for k in range(N):
            g = self.fg(np.r_[X.ravel(), torques], p)[1][4:M].reshape(N, 4)
            X[k + 1] = -g[k]                           # g_k = X_{k+1} - F(X_k, u_k), with X_{k+1} still 0
        return X

    def solver(self, opts, name="s", extra=None):
        return ca.nlpsol(name, "ipopt", self.lib, {"print_time": False, "ipopt": opts} | (extra or {}))

    def solve(self, opts, guess, p=None, extra=None):
        s = self.solver(opts, extra=extra)
        sol = s(**guess, p=self.p if p is None else p, **self.bounds)
        st = s.stats()
        return {k: np.asarray(sol[k]).ravel() for k in ("x", "lam_g", "lam_x", "g")} | dict(
            f=float(sol["f"]), status=st["return_status"], it=st["iter_count"], ok=st["success"])

def dev(X):
    """Pendulum angle from upright [deg], wrapped to +-180."""
    return np.rad2deg(np.asarray(X)[..., 1] % (2 * np.pi) - np.pi)

def states(w):
    return w[:M].reshape(N + 1, 4)
