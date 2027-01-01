"""Build design B on a scratch copy, in two steps, from the first prototype's git history (read only) and main's files.
    step1/  the pure move, ten files: ocp.py becomes nmpc.py, control.nmpc moves into it as nmpc.controller.
    step2/  design B: the form declares every setting with its value; a block is handed its group as one object."""
import json, re, shutil, subprocess
from pathlib import Path

S = Path("/tmp/claude-1000/s/866681969438/scratchpad/redesign")
A = S / "proto/repo"
MAIN, MOVE = "5aba62f", "215abd4"


def show(rev, path):
    return subprocess.run(["git", "-C", str(A), "show", f"{rev}:{path}"], capture_output=True, text=True, check=True).stdout


def tree(rev, to):
    shutil.rmtree(to, ignore_errors=True)
    to.mkdir(parents=True)
    tar = subprocess.run(["git", "-C", str(A), "archive", rev], capture_output=True, check=True).stdout
    subprocess.run(["tar", "-x", "-C", str(to)], input=tar, check=True)


def once(text, old, new, count=1):
    assert text.count(old) == count, (text.count(old), old[:90])
    return text.replace(old, new)


def merged(nmpc, solvers, options=None):
    """nmpc.py with the solvers' functions inside it, before `controller`."""
    body = solvers[solvers.index("\ndef _compiled("):]                       # every function and SOLVERS
    head = solvers[:solvers.index("\ndef _compiled(")]
    constants = [l for l in head.splitlines() if re.match(r"^[A-Z_]+ = ", l) and not l.startswith("OPTIONS")]
    assert not constants, constants
    nmpc = once(nmpc, "import solvers\n", "")
    nmpc = once(nmpc, "import time\n", "import fcntl\nimport hashlib\nimport subprocess\nimport tempfile\nimport time\nfrom pathlib import Path\n")
    nmpc = once(nmpc, "\n\ndef controller(", "\n" + body.rstrip("\n") + "\n\n\ndef controller(")
    if options:
        nmpc = nmpc.replace("solvers.OPTIONS", options)
    return nmpc.replace("solvers.SOLVERS", "SOLVERS").replace("solvers.py", "this file")


# ---- step 1: the pure move, ten files
one = S / "protoB/step1"
tree(MOVE, one)
(one / "nmpc.py").write_text(merged((one / "nmpc.py").read_text(), (one / "solvers.py").read_text()))
(one / "solvers.py").unlink()
for name in ("bench.py", "tests/test_nmpc.py"):
    text = (one / name).read_text()
    text = text.replace("import solvers\n", "").replace("solvers.", "nmpc.")
    (one / name).write_text(text)
(one / "pyproject.toml").write_text(once((one / "pyproject.toml").read_text(), '"solvers", ', ""))
assert not any(w in "".join((one / n).read_text() for n in ("bench.py", "tests/test_nmpc.py", "pyproject.toml", "control.py"))
               for w in ("solvers.", "import solvers", '"solvers"'))

# ---- step 2: design B
two = S / "protoB/step2"
shutil.rmtree(two, ignore_errors=True)
shutil.copytree(one, two)
fields = json.load(open(S / "check/fields_main.json"))
NAMES = [f["name"][5:] for f in fields if f["name"].startswith("nmpc_")]
assert len(NAMES) == 27
by_length = "|".join(sorted(NAMES, key=len, reverse=True))


def prefixed(text):
    """s.<setting> -> s.nmpc_<setting>."""
    return re.sub(rf"\bs\.({by_length})\b", r"s.nmpc_\1", text)


# nmpc.py: the first prototype's, without its class of settings, reading the form's names
a = (A / "nmpc.py").read_text()
start, end = a.index("class Settings(_Settings):"), a.index("def limits(s):")
block = a[start:end]
a = a[:start] + a[end:]
a = once(a, "from runlab import Settings as _Settings\n\n", "")
a = once(a, "from form import choice, count, number, switch, when\n", "")
old_limits = a[a.index("def limits(s):"):a.index("def problem(")]
a = once(a, old_limits, '''def limits(s):
    """The limits of the settings `s` on the two angles [rad], (2, 2): a row for theta and one for alpha, (min, max);
    NaN for none."""
    return np.array([[s.theta_min, s.theta_max], [s.alpha_min, s.alpha_max]], dtype=float)


''')
solvers_head = (A / "solvers.py").read_text()
a = merged(a, solvers_head, options="c.NMPC_OPTIONS")
a = prefixed(a)
a = once(a, 'raise ValueError("NMPC: `disturbance` is on and no time constant of an estimated disturbance was given")',
         'raise ValueError("NMPC: nmpc_disturbance is on, and no time constant of an estimated disturbance was given "\n'
         '                         "(push_tau): no disturbance is estimated")')
a = a.replace("a setting of `s` (Settings)", "a setting of `s`, the NMPC's group of the form (bench.settings), without its `nmpc_`")
a = a.replace("settings `s` (Settings)", "settings `s`")
(two / "nmpc.py").write_text(a)

# the reasons, per setting, as the first prototype wrote them above each declaration
reasons, pending = {}, []
for line in block.splitlines()[1:]:
    m = re.match(r"    (\w+) = ", line)
    if line.strip().startswith("#"):
        pending.append(line)
    elif m:
        reasons[m.group(1)], pending = pending, []
    elif not line.strip():
        pending = pending if pending else []
assert set(reasons) == set(NAMES), set(NAMES) ^ set(reasons)

# config.py: main's, where the dict NMPC becomes the solvers' options alone
cfg = show(MAIN, "config.py")
first, last = cfg.index("# Nonlinear MPC (control.nmpc;"), cfg.index("# Friction identification, step 1")
options_comment = solvers_head[solvers_head.index("# The solvers' own options."):solvers_head.index("OPTIONS = dict(")]
options = solvers_head[solvers_head.index("OPTIONS = dict("):solvers_head.index("\n\ndef _compiled(")].rstrip() + "\n"
options = options.replace("OPTIONS = dict(", "NMPC_OPTIONS = dict(").replace("\n               ", "\n                    ")
cfg = cfg[:first] + options_comment.replace("# The solvers' own options.", "# The options of the NMPC's solvers (nmpc.py), not on the form.") + options + "\n" + cfg[last:]
assert "NMPC[" not in cfg and "NMPC =" not in cfg
(two / "config.py").write_text(cfg)

# bench.py: main's form with each value typed in its declaration, and the hand-over of one object
b = (one / "bench.py").read_text()
literal = {'c.NMPC["solver"]': '"IPOPT"', 'c.NMPC["period"]': "0.005", 'c.NMPC["substeps"]': "3", 'c.NMPC["horizon"]': "0.5",
           'c.NMPC["control_horizon"]': "None", 'c.NMPC["q_pendulum"]': "131.312", 'c.NMPC["q_arm"]': "3.64756",
           'c.NMPC["q_pendulum_rate"]': "0.0", 'c.NMPC["q_arm_rate"]': "0.0", 'c.NMPC["r"]': "400.0",
           'c.NMPC["r_change"]': "1600.0", 'c.NMPC["preview"]': "False", 'c.NMPC["u_min"]': "-c.MAX_TORQUE",
           'c.NMPC["u_max"]': "c.MAX_TORQUE", 'c.NMPC["rate"]["on"]': "False", 'c.NMPC["rate"]["min"]': "-0.025",
           'c.NMPC["rate"]["max"]': "0.025", 'c.NMPC["soft"]["on"]': "False", 'c.NMPC["soft"]["linear"]': "1e5",
           'c.NMPC["soft"]["quadratic"]': "3282.81", 'c.NMPC["terminal"]["weight"]': "1.0",
           'c.NMPC["terminal"]["constraint"]': "False", 'c.NMPC["disturbance"]': "False"}
for old, new in literal.items():
    b = once(b, old + ",", new + ",")
b = once(b, '''def _angle_limit(joint, side, label):
    limit = c.NMPC[joint][side]
    return _number(None if limit is None else _deg(limit), "NMPC", label, "deg",
''', '''def _angle_limit(joint, label):
    return _number(None, "NMPC", label, "deg",
''')
for joint, side, name in (("arm", "min", "Arm angle min"), ("arm", "max", "Arm angle max"),
                          ("pendulum", "min", "Pendulum angle min"), ("pendulum", "max", "Pendulum angle max")):
    b = once(b, f'_angle_limit("{joint}", "{side}", "{name}")', f'_angle_limit("{joint}", "{name}")')
for name in NAMES:                                                  # each setting's reason above its declaration
    m = re.search(rf"^    nmpc_{name} = ", b, re.M)
    assert m, name
    if reasons[name]:
        b = b[:m.start()] + "\n".join(reasons[name]) + "\n" + b[m.start():]
b = once(b, "Every default comes from config.py.", "A setting of the form is declared here, once, with its value and the reason for it;\nwhat the form does not show is in config.py.")
b = once(b, "from pathlib import Path\n", "from pathlib import Path\nfrom types import SimpleNamespace\n")
b = once(b, '''# ---- the run
''', '''_TO_SI = {"deg": np.deg2rad, "deg/s": np.deg2rad}


def settings(cfg, group):
    """The settings of one group of the form as a block reads them: one object with an attribute per setting, named as
    on the form. A setting declared in deg or deg/s arrives in rad or rad/s; an empty one is None."""
    held = {}
    for name, p in type(cfg).param.objects(instance=False).items():
        if (p.metadata or {}).get("group") == group:
            value, to_si = getattr(cfg, name), _TO_SI.get(p.metadata.get("unit"))
            held[name] = value if value is None or to_si is None else float(to_si(value))
    if not held:
        raise ValueError(f"the form has no group {group!r}")
    return SimpleNamespace(**held)


# ---- the run
''')
old = b[b.index("def _output_limits(cfg):"):b.index("def _controller(cfg):")]
b = once(b, old, "")
old = b[b.index("    return nmpc.controller(**c.NMPC | dict("):b.index("def _estimator(cfg):")]
b = once(b, old, '''    pushes = cfg.sees == "EKF" and cfg.ekf_push                     # the EKF estimates a disturbance
    return nmpc.controller(settings(cfg, "NMPC"), dt=c.DT, friction_arm=c.EKF["friction_arm"],
                           friction_pend=c.EKF["friction_pend"], reference=_reference(cfg),
                           length=cfg.sees == "EKF" and cfg.ekf_length, push_tau=cfg.ekf_push_tau if pushes else None)


''')
b = once(b, "        limits = np.array([list(joint.values()) for joint in _output_limits(cfg).values()], dtype=float)   # None: nan\n",
         '        limits = nmpc.limits(settings(cfg, "NMPC"))                 # rad; nan: none\n')
b = once(b, '''            sides = {joint: np.rad2deg(np.array(list(limit.values()), dtype=float))     # None: nan
                     for joint, limit in _output_limits(self.config).items()}
            limits = dict(arm=bound_refs(sides["arm"], THETA), pendulum=bound_refs(sides["pendulum"], ALPHA))
''', '''            arm, pendulum = np.rad2deg(nmpc.limits(settings(self.config, "NMPC")))      # nan: none
            limits = dict(arm=bound_refs(arm, THETA), pendulum=bound_refs(pendulum, ALPHA))
''')
assert "c.NMPC" not in b and "_output_limits" not in b
(two / "bench.py").write_text(b)

# the tests: the first prototype's, with the settings built by the form
t = (A / "tests/test_nmpc.py").read_text()
t = once(t, "import solvers\n", "")
t = once(t, "import config as c\n", "import bench\nimport config as c\n")
t = t.replace("solvers.OPTIONS", "c.NMPC_OPTIONS").replace("solvers.", "nmpc.")
t = once(t, '''    """The NMPC's settings with N stages and with these changed."""
    return nmpc.Settings(**dict(horizon=N * nmpc.Settings().period) | changed)
''', '''    """The NMPC's settings as the bench hands them, with N stages and with these changed (named without `nmpc_`; a
    limit on an angle in degrees, as on the form). The EKF estimates a disturbance, so that the form lets the OCP use
    one."""
    changed = dict(horizon=N * bench.Config().nmpc_period) | changed
    cfg = bench.Config(controller="NMPC", sees="EKF", ekf_push=True,
                       **{f"nmpc_{name}": value for name, value in changed.items()})
    return bench.settings(cfg, "NMPC")
''')
t = prefixed(t)
t = once(t, "    assert read == set(nmpc.Settings.param) - {\"name\"}\n", "    assert read == set(vars(settings()))\n")
t = t.rstrip("\n") + '''


def test_a_disturbance_that_nothing_estimates_is_refused():
    with pytest.raises(ValueError, match="nmpc_disturbance"):
        nmpc.problem(settings(disturbance=True), **MODEL)
'''
(two / "tests/test_nmpc.py").write_text(t)
print("built", one, "and", two)
