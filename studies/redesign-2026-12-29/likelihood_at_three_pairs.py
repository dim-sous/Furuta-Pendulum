"""The friction identification's negative log-likelihood (sysid.negative_log_likelihood) at three pairs (b, tau_C), on a
record of 20 s made as sysid.likelihood_grid makes its own (the same torque pulses, the same seed). Prints the three
values in full, to compare the code before a step with the code after it.
Run in the pendulum's repository: uv run --no-sync python <this file> <out.json>"""
import json
import sys
import time

import numpy as np

import config as c
import control
import run
import sysid

L, duration = c.LIKELIHOOD, 20.0
n = round(duration / c.DT)
n_pulse, n_cycle = round(L["pulse"] / c.DT), round((L["pulse"] + L["coast"]) / c.DT)
amplitudes = np.random.default_rng(L["seed"]).uniform(-L["max_torque"], L["max_torque"], n // n_cycle + 1)
torque = lambda t: amplitudes[round(t / c.DT) // n_cycle] if round(t / c.DT) % n_cycle < n_pulse else 0.0
t, x, u, *_ = run.simulate([0, 0, 0, 0], duration, control.open_loop(torque), True, c.DT, c.RK4_SUBSTEPS,
                           friction_arm=c.FRICTION_ARM)
y = np.array([run.encoder(xk) for xk in x[:-1]])
b0, tau0 = c.FRICTION_ID["viscous"], c.FRICTION_ID["coulomb"]
out = {}
for b, tau in ((b0, tau0), (0.5 * b0, 0.0), (1.5 * b0, 2.5 * tau0)):
    began = time.time()
    nll, broke = sysid.negative_log_likelihood(b, tau, y, u)
    out[f"b={b!r}, tau_C={tau!r}"] = nll
    print(f"b = {b:.4e}, tau_C = {tau:.4e}: NLL = {nll!r} (broke at {broke}), {time.time() - began:.1f} s")
print(len(y), "readings; the arm's speed up to", float(np.abs(x[:, 2]).max()), "rad/s")
json.dump(out, open(sys.argv[1], "w"), indent=1)
