"""All plant parameters and settings (viz.py keeps only layout and styling constants). What a run may change starts from
the values here (bench.py, the Lab's form); the rest is the same for every run.
SI units; angles in radians (deg() converts from degrees). Sources [n] are the References in docs/math.md.
"""
from numpy import deg2rad as deg, pi

G = 9.81                                # m/s^2 [7]

# The plant [6]. The arm and the pendulum are uniform rods pivoted at one end (model.rod gives their centres of mass
# and inertias). The controllers and the EKF always use these values; a run may simulate a plant that differs.
PLANT = dict(motor=1.0,                 # motor strength: torque on the arm per torque asked for
             m_arm=0.095,               # kg
             l_arm=0.085,               # m, motor axis to pendulum pivot
             j_rotor=4.0e-6 + 0.6e-6,   # kg m^2, motor rotor + module attachment hub, about the motor axis
             m_pend=0.024,              # kg
             l_pend=0.129)              # m, pivot to tip

# Friction torque per joint [4]: viscous [N m s/rad], Coulomb and breakaway [N m], breakaway speed [rad/s]
FRICTION_ARM = dict(viscous=1e-3,       # [7]
                    coulomb=1.02e-4,    # [5]
                    breakaway=2.03e-4,  # [5]
                    w_breakaway=0.1)    # not published by [5]; default of [4]
FRICTION_PEND = dict(viscous=5e-5,      # [7]
                     coulomb=0.0,       # no published value
                     breakaway=0.0,
                     w_breakaway=0.1)

# Simulation
DT = 1e-3                               # s, controller sample period; the torque is held constant over each period
RK4_SUBSTEPS = 4                        # RK4 steps per sample period: integration step DT / RK4_SUBSTEPS
ENERGY_TOL = 1e-6                       # J, largest allowed |E(t) - E(0) - motor work + friction loss|

# Every controller's torque is capped at MAX_TORQUE, the real motor's limit at 10 V [6]: controllers are compared
# under the same rule.
MAX_TORQUE = 0.05                       # N m

# PID on the pendulum angle plus PID on the arm angle (target REFERENCE), summed; gains set by hand or by tune.py.
# Kp [N m/rad], Ki [N m/(rad s)], Kd [N m s/rad]; the *_arm gains have the same units.
PID_GAINS = dict(Kp_pendulum=0.673346, Ki_pendulum=5.97908e-10, Kd_pendulum=0.0450316, Kp_arm=-0.0738805, Ki_arm=-0.000453746, Kd_arm=-0.0302108)

# Gain tuning (tune.py, which prints new gains to paste into PID_GAINS). It minimizes, summed over the starts, the
# integral over `horizon` of (pendulum error / max_pendulum_error)^2 + (arm error / max_arm_error)^2
# + (torque / max_torque)^2. Each start is the pendulum at rest at alpha0 with the arm at 0, on one side of
# upright only (180 deg + d mirrors 180 deg - d); starts are added one at a time. PID_GAINS is the first guess,
# and the sign of each gain is kept. Afterwards the tuned gains are run from `check_starts` for `check_t_end`.
TUNE = dict(starts=deg([175, 170, 165, 160]),
            horizon=3.0,                        # s, multiple of DT
            friction=True,
            max_pendulum_error=deg(5),          # rad
            max_arm_error=deg(30),              # rad
            max_torque=MAX_TORQUE,              # N m
            cap=float("inf"),                   # N m, torque cap inside the tuning loop: none (see tune.py)
            max_iter=200,                       # IPOPT iterations per stage
            check_starts=deg([140, 145, 150, 155, 160, 165, 170, 175]),
            check_t_end=10.0)                   # s

# Swing-up by energy control (Astrom & Furuta 2000 [17]), its torque capped at MAX_TORQUE. The PID takes over
# within `enter` of upright [9] and hands back only beyond `leave` (hysteresis), so the PID's own overshoot while
# catching does not cut it off.
SWING_UP = dict(k=50.0,                         # N m/J, torque per joule of missing pendulum energy
                enter=deg(20),                  # rad from upright
                leave=deg(45))                  # rad from upright

# A run: what it starts from, unless told otherwise. x0 = [theta, alpha, theta_dot, alpha_dot]; alpha = 0 hanging down,
# +-pi upright.
RUN = dict(controller="swing-up+PID", sees="truth", t_end=10.0, x0=[0.0, 0.0, 0.0, 0.0])   # t_end: s, multiple of DT

# The arm angle to hold, for every controller with feedback: 0 until t, then theta, a step.
REFERENCE = dict(theta=0.0,                     # rad
                 t=0.0)                         # s, multiple of DT

# The open-loop torque: none, one pulse, or a sine all through the run.
TORQUE = dict(shape="none", size=0.02,          # N m
              start=0.5, length=0.1,            # s, of the pulse
              frequency=2.06)                   # Hz, of the sine: small swings about hanging down, arm free (linearised)

# Disturbance: a tap on the pendulum, a torque pulse on its joint (not capped: it is not the controller), once the
# swing-up has balanced the pendulum.
TAP = dict(size=0.0,                            # N m, 0: no tap
           t=5.0,                               # s, start
           duration=0.02)                       # s, multiple of DT

# What the key numbers call upright and balanced (bench.py).
UPRIGHT = deg(2)                        # rad from upright
BALANCED_FROM = 5.0                     # s: the balancing chatter is measured from here to the end

# Encoders on both joints: 2048 counts per revolution in quadrature [21]. A reading is the angle rounded to whole
# counts, zero where the model's angles are zero (a calibrated encoder).
ENCODER_RESOLUTION = 2 * pi / 2048      # rad per count

# The arm friction identified by friction identification step 1 (printed by sysid.py, pasted here):
# viscous [N m s/rad], Coulomb [N m]. The EKF's arm model uses it.
FRICTION_ID = dict(viscous=9.9945e-04, coulomb=1.1141e-04)

# State estimation from the two encoder angles, for runs whose controller sees the EKF: a continuous-discrete extended
# Kalman filter (estimator.py) [18]. Its arm friction is viscous + Coulomb as identified from encoder data
# (FRICTION_ID; Coulomb smoothed over 0.01 rad/s, the band of the Simscape default breakaway speed 0.1 rad/s
# [4]), while the truth keeps its Stribeck law, so the filter never has the truth's model; its pendulum friction is
# still the plant's viscous value. Process noise: white torque noise on the arm's and the pendulum's joints,
# entering as the motor torque and the tap do, of intensity Q_c per joint, chosen on a sweep (2026-12-23): 3e-9,
# the lowest value tried at which the NMPC keeps the pendulum after a 40 mN m tap (1e-9 loses it); larger values
# shrink the swing after a tap a little and add chatter. Measurement: the angles plus white noise of variance R,
# the rounding error's resolution^2 / 12 per angle [19, sec. 4.2]. The filter starts from the first reading with
# zero velocities, uncertain by P0_std (the angles: the same rounding error).
EKF = dict(friction_arm=dict(viscous=FRICTION_ID["viscous"], coulomb=FRICTION_ID["coulomb"],
                             breakaway=FRICTION_ID["coulomb"], w_breakaway=0.1),   # breakaway = Coulomb: no Stribeck
           friction_pend=dict(FRICTION_PEND, coulomb=0.0, breakaway=0.0),
           Q_c=[3e-9, 3e-9],                    # (N m)^2 s, arm joint, pendulum joint
           R=[ENCODER_RESOLUTION**2 / 12] * 2,  # rad^2, theta, alpha
           P0_std=[ENCODER_RESOLUTION / 12**0.5] * 2 + [1.0, 1.0],   # rad, rad, rad/s, rad/s
           # An unknown push on the pendulum's joint as a fifth state, fading as a first-order Gauss-Markov process
           # [31, 25] (estimator.ekf). Off: with it the NMPC keeps the pendulum, but the rates' estimates and the torque get
           # noisier (2026-12-25, FINDINGS.md); with an earlier update no push size worked for both controllers.
           disturbance=dict(on=False, tau=0.05, std=0.005),     # s, N m
           # The pendulum's length as a further state, a factor of PLANT's at the same mass, constant and starting at 1
           # with standard deviation std, not updated within `hold` of upright (estimator.ekf); off: the length is taken
           # as known. The NMPC then predicts with the learnt length too; the PID and the swing-up law do not use it.
           # Tried 2026-12-23 with rods 30% shorter and longer: learnt within 5% in 25 ms of swing-up, and the NMPC then
           # balances the longer one, which it loses otherwise. Without the hold the length drifts while balancing
           # (3.5% in 40 s, mostly from the encoders' rounding).
           length=dict(on=False, std=0.3, hold=deg(20)))   # -, rad from upright

# Nonlinear MPC (nmpc.controller; its OCP and its solvers, nmpc.py; docs/math.md section 10): one law swings up and balances,
# with no switching. Every `period` it solves the optimal control problem over the next `horizon` s, predicting with the
# EKF's model (identified arm friction), and holds the first torque until its next sample (the plant and the EKF keep DT).
# period: 20-40x the closed-loop bandwidth [28], the bandwidth about twice the upright pendulum's unstable pole,
# 12.9 rad/s [29], gives 6-12 ms; 5 ms, the fast end, worked on a real Furuta pendulum, whose swing-up failed above
# 9 ms [27]. substeps: RK4 steps per period in the prediction. Against a fine-step reference, 1.5 s predictions
# along the energy swing-up erred by at most 0.045 deg with 3 steps (a quarter of an encoder count), 0.146 deg
# with 2 (83% of a count: too little margin, as the error is not monotone in the step count near the Coulomb
# band) (2026-11-08). horizon: published swing-up NMPCs predict about the whole swing-up ([27]: 350 ms ahead for a
# 392 ms swing-up); this one swings up in ~0.55 s. Experiments growing from balancing to swing-up (2026-11-08,
# FINDINGS.md): 0.25 s balanced but left the arm unsettled, 0.5 s settled it and caught the pendulum from every
# start tried, hanging rest included. q_pendulum, q_arm, r, r_change: the cost's weights on the squared pendulum and
# arm errors, the squared torque and its squared change per sample, each 1 / (largest acceptable value)^2 (Bryson's
# rule [16]) to six digits; the first three are the PID tuner's (TUNE). q_pendulum_rate, q_arm_rate: the weights on the
# squared rates, 0 as in the PID tuner's cost; [27] weighs each rate 1/500 of the pendulum's angle. terminal: weight,
# beta, times the LQR's cost to go from the last predicted state, 0 for none, as the horizon alone can do [26]; 1, the
# LQR's own cost, against 0 settles a 45 deg step of the arm in 0.73 s, not 1.25 s, for up to 1 deg more lean after a 20
# mN m tap (2026-12-25, FINDINGS.md); more makes up for the finite reach of the linear model [25]; constraint: that
# state must lie where the LQR's law meets the torque's limits. disturbance: predict with the EKF's estimate of the
# disturbance, where it makes one, fading as in the EKF; off: the torque gets noisier and some solves of the swing-up
# take hundreds of iterations (2026-12-25, FINDINGS.md). control_horizon: only the torques before it are free, the later
# ones repeat the last of them [34]; None: the whole horizon. u_min, u_max: the input's limits, inside the cap every
# controller shares. rate: limits on the torque's change per sample, off; their values are the change r_change is made
# from, only a place to start from. arm, pendulum: the limits of the two angles, None for none. soft: whether they may be
# passed, and the weights on the angle past them and on its square; linear is above the hard limits' largest Lagrange
# multiplier per period in swing-ups with the arm within +-80, 60, 45 and 30 deg: 4.3e3, 7.4e3, 9.6e4 and 2.4e4 1/rad
# (2026-12-25, FINDINGS.md), so the penalty is exact there [15].
# preview: predict with the reference's future values, not with the present one held over the horizon; off, as the PID
# cannot look ahead either. solver: a name of nmpc.SOLVERS. "IPOPT" [14] solves every OCP to convergence, with the exact
# Hessian; "RTI" is the real-time iteration [36]: IPOPT for the first OCP only, then one iteration for each. options: the
# solvers' own. ipopt_warm: those added from the second OCP on, which starts from the previous solution and its
# multipliers; with a small initial barrier parameter IPOPT stays near that start (measured 2026-11-08: about 3
# iterations per sample once the swing-up is under way, 10-65 in its first 0.2 s, against 24-88 without). qp: the QP
# solver of the real-time iteration, one of CasADi's by its name: HPIPM [37]; a QP solver's own options are under its
# name. hpipm's inf stands for "no limit": at CasADi's 1e8, times the smallest multiplier HPIPM keeps, 1e-16, the
# complementarity cannot fall below its tolerance 1e-8: 6 of 599 QPs of a swing-up then ran to the iteration limit at
# the right answer, and none with 1e6, while no state moved by more than 3 in a step (2026-12-26, FINDINGS.md).
NMPC = dict(solver="IPOPT",
            options=dict(ipopt=dict(tol=1e-7, max_iter=3000, print_level=0, sb="yes"),
                         ipopt_warm=dict(warm_start_init_point="yes", mu_init=1e-8, warm_start_bound_push=1e-9,
                                         warm_start_bound_frac=1e-9, warm_start_slack_bound_push=1e-9,
                                         warm_start_slack_bound_frac=1e-9, warm_start_mult_bound_push=1e-9),
                         qp="hpipm", hpipm=dict(inf=1e6)),
            period=0.005,                                   # s, multiple of DT
            substeps=3,                                     # RK4 steps per period
            horizon=0.5,                                    # s, multiple of period
            control_horizon=None,                           # s, multiple of period, at most the horizon
            q_pendulum=131.312,                             # 1/rad^2: 1 / (5 deg)^2
            q_arm=3.64756,                                  # 1/rad^2: 1 / (30 deg)^2
            q_pendulum_rate=0.0, q_arm_rate=0.0,            # s^2/rad^2, 0: no term
            r=400.0,                                        # 1/(N m)^2: 1 / (0.05 N m)^2
            r_change=1600.0,                                # 1/(N m)^2: 1 / (0.025 N m)^2, the full range in ~10 ms
            u_min=-MAX_TORQUE, u_max=MAX_TORQUE,            # N m
            rate=dict(on=False, min=-0.025, max=0.025),     # N m per sample
            arm=dict(min=None, max=None), pendulum=dict(min=None, max=None),    # rad
            soft=dict(on=False, linear=1e5,                 # 1/rad
                      quadratic=3282.81),                   # 1/rad^2: 1 / (1 deg)^2
            terminal=dict(weight=1.0, constraint=False),
            disturbance=False,
            friction_arm=EKF["friction_arm"], friction_pend=EKF["friction_pend"],
            preview=False)

# Friction identification, step 1 (sysid.py): from rest, with no controller, the motor torque steps through
# `levels` log-spaced magnitudes per direction, run monotonically from -torque_max to +torque_max as in Quanser's own
# test [5], so each step starts near the previous steady state. Each level is held for `wait` s to settle, then the
# arm speed is measured from encoder counts over `average` s. At steady state the torque equals the arm's friction
# at that speed, and linear least squares fits viscous + Coulomb friction to the points.
SYSID = dict(torque_min=3e-4, torque_max=3e-2,  # N m: steady speeds from about 0.1 to 30 rad/s
             levels=20,                         # per direction
             wait=20.0, average=10.0)           # s, multiples of DT

# Friction identification, step 2a (sysid.py): the likelihood surface. One open-loop experiment from rest records
# the torques and the encoder readings: torque pulses of `pulse` s, each followed by `coast` s at zero, with
# amplitudes uniform in +-max_torque from a generator seeded by `seed`. The EKF (config.EKF, its arm friction
# viscous + Coulomb) runs over the record for each (b, tau_C) of a grid spanning the factors b_range x tau_range
# of FRICTION_ID, with the EKF's Q_c set to Q_c here; its negative log-likelihood sums -log p(y_k | readings before
# k) [22, sec. 12.1.1, eqs. (12.5)-(12.6)]. Q_c: with the truth inside the filter's model class (truth_arm), 1e-8 puts
# the minimum on the grid point nearest the truth, 1e-7 puts tau_C 82% too high (2026-12-23).
LIKELIHOOD = dict(duration=300.0, pulse=0.5, coast=0.5, max_torque=6e-3, seed=1,   # s, s, s, N m
                  Q_c=1e-8,                                                        # (N m)^2 s per joint, fixed
                  b_range=(0.5, 1.5), tau_range=(0.0, 2.5), points=7,              # factors of FRICTION_ID; per axis
                  truth_arm=None)   # None: the truth is FRICTION_ARM. DIAGNOSTIC ONLY, never a result: a known-answer
                                    # test with the truth inside the EKF's model class, e.g.
                                    # dict(FRICTION_ARM, breakaway=FRICTION_ARM["coulomb"]) (viscous + Coulomb)

SYSID_RUN = ["steady_state"]            # which of sysid.py's methods to run: "steady_state" (2 min), "likelihood_grid" (30 min)

# Output
RESULTS_DIR = "results"
SCENE_FPS = 25                          # frames per second of the 3D scene
TRAIL_S = 1.0                           # s of pendulum-tip trail in the scene
