"""plant.py: nominal modules plus a plant whose rod mass, rod length, friction or motor gain is off by a factor s."""
import sys, warnings, importlib.util, types; sys.path.insert(0, "/home/user/Furuta-Pendulum"); sys.dont_write_bytecode = True; warnings.filterwarnings("ignore")
import numpy as np, casadi as ca, config as c, model
NOM = {k: getattr(c, k) for k in ("M_PEND", "L_PEND", "D_PEND", "J_PEND")}
def scale_fr(d, s): return {k: v * (s if k != "w_breakaway" else 1) for k, v in d.items()}
def make(what, s):
    """(model module of the perturbed plant, friction factor, motor gain); config is restored afterwards."""
    m, L = (s if what == "mass" else 1.0), (s if what == "length" else 1.0)
    c.M_PEND, c.L_PEND, c.D_PEND, c.J_PEND = NOM["M_PEND"] * m, NOM["L_PEND"] * L, NOM["D_PEND"] * L, tuple(m * L**2 * j for j in NOM["J_PEND"])
    sp = importlib.util.spec_from_file_location("plant_model", "/home/user/Furuta-Pendulum/model.py"); mod = importlib.util.module_from_spec(sp); sp.loader.exec_module(mod)
    off = {k: getattr(c, k) for k in NOM}
    for k, v in NOM.items(): setattr(c, k, v)
    build = mod.dynamics
    def dynamics(*args, **kw):          # model.dynamics reads config when it is called: show it the perturbed plant then
        for k, v in off.items(): setattr(c, k, v)
        try: return build(*args, **kw)
        finally:
            for k, v in NOM.items(): setattr(c, k, v)
    mod.dynamics = dynamics
    return mod, (s if what == "friction" else 1.0), (s if what == "motor" else 1.0)
