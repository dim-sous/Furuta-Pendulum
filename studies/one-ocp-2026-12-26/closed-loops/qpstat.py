"""Closed loop with RTI and input limits -30..45 mN m, the true state: HPIPM's own statistics at each OCP near t = 0.225 s."""
import sys; root, mode = sys.argv[1:3]; sys.path.insert(0, root)
import numpy as np, casadi as ca
made = []
real = ca.conic
def conic(name, kind, qp, opts):
    if mode == "qpoases":
        kind, opts = "qpoases", dict(printLevel="none", error_on_fail=False)
    elif mode != "default":
        tol = float(mode); opts = opts | dict(hpipm=dict(res_g_max=tol, res_b_max=tol, res_d_max=tol, res_m_max=max(tol, 1e-10)))
    s = real(name, kind, qp, opts); made.append(s); return s
ca.conic = conic
import bench, config as c; bench.stamp = lambda s: None
import control
cfg = bench.Config(controller="NMPC", sees="truth", nmpc_solver="RTI", duration=0.3, nmpc_u_min=-0.03, nmpc_u_max=0.045)
build = bench._controller
def controller(cfg):
    f = build(cfg)
    def g(t, x):
        u = f(t, x)
        if made and abs(t / 0.005 - round(t / 0.005)) < 1e-9 and 0.215 <= t <= 0.235:
            st = made[-1].stats()
            print(f"  t = {t:.3f} s: u_0 = {1e3 * u:10.6f} mN m, status {st['return_status']}, iterations {st.get('iter_count')}, success {st['success']}")
        return u
    return g
bench._controller = controller
r = bench.run(cfg)
