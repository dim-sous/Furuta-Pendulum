# Methods

How the simulation and its controllers work: the model, the numerics, and each controller's law, with sources.

## 1. Model

### The system

A Quanser QUBE-Servo 2 with its rotary pendulum module. A DC motor turns a horizontal arm; a pendulum hangs
from a free joint at the arm's tip and swings in the plane perpendicular to the arm. One input (the motor
torque $u$) drives two degrees of freedom, so the system is underactuated.

State $x = [\theta,\ \alpha,\ \dot\theta,\ \dot\alpha]$:

- $\theta$: arm angle about the upward vertical, counter-clockwise seen from above.
- $\alpha$: pendulum angle about the arm's outward axis (right-hand rule); $\alpha = 0$ hanging down,
  $\alpha = \pm\pi$ upright.

The angles follow Cazzolato & Prime [1]. One difference: [1] puts the pendulum's x axis along the rod and z
on the pivot axis, while here x is the pivot axis and z the rod, so their $J_{2xx}, J_{2yy}, J_{2zz}$ are
$I_{p,zz}, I_{p,yy}, I_{p,xx}$ here.

### Kinematics

Two rotations place each body: the arm frame is $R_a = R_z(\theta)$ (x along the arm, z up) and the pendulum
frame is $R_p = R_z(\theta)\thinspace R_x(\alpha)$, with the pendulum along its $-z$ axis. The centres of mass are

```math
r_a = R_a \begin{bmatrix} d_a \\ 0 \\ 0 \end{bmatrix},\qquad
r_p = R_a \begin{bmatrix} L_a \\ 0 \\ 0 \end{bmatrix} + R_p \begin{bmatrix} 0 \\ 0 \\ -d_p \end{bmatrix},
```

their velocities are $v = \frac{\partial r}{\partial q}\dot q$ with $q = [\theta,\ \alpha]$, and the angular
velocities in body axes follow from $[\omega]_\times = R^\top \dot R$ [3]:

```math
\omega_a = \begin{bmatrix} 0 \\ 0 \\ \dot\theta \end{bmatrix},\qquad
\omega_p = \begin{bmatrix} \dot\alpha \\ \dot\theta \sin\alpha \\ \dot\theta \cos\alpha \end{bmatrix}.
```

The energies below are expanded from these definitions by hand. `tests/test_model.py` derives them from the two
rotations with CasADi [2] and checks that they agree.

### Energy and equations of motion

Each body contributes translational energy of its centre of mass plus rotational energy about it, with its
full inertia tensor $I$ (about the centre of mass, in body axes) [3]. The motor rotor and hub add $J_m$:

```math
T = \tfrac12 J_m \dot\theta^2
  + \tfrac12 m_a \lVert v_a\rVert^2 + \tfrac12\, \omega_a^\top I_a\, \omega_a
  + \tfrac12 m_p \lVert v_p\rVert^2 + \tfrac12\, \omega_p^\top I_p\, \omega_p,
\qquad
V = -m_p\, g\, d_p \cos\alpha .
```

With the velocities above, $\lVert v_a\rVert^2 = d_a^2\dot\theta^2$ and
$\lVert v_p\rVert^2 = (L_a\dot\theta + d_p\cos\alpha\thinspace\dot\alpha)^2 + d_p^2\sin^2\alpha\thinspace(\dot\theta^2 + \dot\alpha^2)$.
Collected by the velocities,

```math
T = \tfrac12\big(J_0 + (m_p d_p^2 + I_{p,yy})\sin^2\alpha + I_{p,zz}\cos^2\alpha\big)\,\dot\theta^2
  + m_p L_a d_p \cos\alpha\;\dot\theta\dot\alpha
  + \tfrac12 (I_{p,xx} + m_p d_p^2)\,\dot\alpha^2,
```

with $J_0 = J_m + I_{a,zz} + m_a d_a^2 + m_p L_a^2$. `model.py` writes this $T$ and $V$, for a rod's
$I_{p,xx} = I_{p,yy}$ and $I_{p,zz} = 0$ (Parameters, below), and CasADi does the rest. In this short form the
equations of motion take a tenth of the operations that they take when CasADi starts from the rotation matrices, and
the exact Hessian of one RK4 step, which the NMPC needs (section 10), a twentieth.

Lagrange's equations with generalised forces [3],

```math
\frac{d}{dt}\frac{\partial L}{\partial \dot q} - \frac{\partial L}{\partial q} = Q,\qquad L = T - V,\qquad
Q = \begin{bmatrix} u - \tau_a(\dot\theta) \\ d - \tau_p(\dot\alpha) \end{bmatrix},
```

where $\tau_a$ and $\tau_p$ are the friction torques of the arm and pendulum joints and $d$ is a disturbance
torque on the pendulum's joint, zero except during a tap (section 6). Expanding the time
derivative gives $M(q)\thinspace \ddot q = Q + \frac{\partial L}{\partial q} - \frac{\partial^2 L}{\partial \dot q\thinspace \partial q}\thinspace \dot q$
with the mass matrix $M = \frac{\partial^2 L}{\partial \dot q^2}$; `model.dynamics` solves this for
$\ddot q$. Written out, the result is

```math
\begin{aligned}
&\big(J_0 + (m_p d_p^2 + I_{p,yy})\sin^2\alpha + I_{p,zz}\cos^2\alpha\big)\,\ddot\theta
 + m_p L_a d_p \cos\alpha\;\ddot\alpha
\\ &\qquad + (m_p d_p^2 + I_{p,yy} - I_{p,zz})\sin 2\alpha\;\dot\theta\dot\alpha
 - m_p L_a d_p \sin\alpha\;\dot\alpha^2 = u - \tau_a(\dot\theta), \\[4pt]
&m_p L_a d_p \cos\alpha\;\ddot\theta + (I_{p,xx} + m_p d_p^2)\,\ddot\alpha
 - \tfrac12 (m_p d_p^2 + I_{p,yy} - I_{p,zz})\sin 2\alpha\;\dot\theta^2
 + m_p g d_p \sin\alpha = d - \tau_p(\dot\alpha).
\end{aligned}
```

This is Cazzolato & Prime's full model, their eq. (19) [1],
plus the rotor and hub inertia and friction. They point out that most published Furuta models drop the
pendulum's own inertia terms ($I_{p,yy}\sin^2\alpha$ and the velocity terms that come with it); the classic
QUBE workbook model [9] drops them too. They are kept here.

### Friction

Both joints use the smooth Stribeck law of the MathWorks Simscape "Rotational Friction" block [4], the block
Quanser used to model the QUBE-Servo 2 motor [5]:

```math
\tau(\omega) = \sqrt{2e}\,(\tau_{brk} - \tau_C)\, e^{-(\omega/\omega_{St})^2}\, \frac{\omega}{\omega_{St}}
 + \tau_C \tanh\!\Big(\frac{\omega}{\omega_C}\Big) + b\,\omega,
\qquad \omega_{St} = \sqrt2\,\omega_{brk},\quad \omega_C = \omega_{brk}/10 .
```

In plain terms: viscous drag $b\omega$, a Coulomb level $\tau_C$ reached smoothly within about $\omega_C$,
and a Stribeck term that lifts the Coulomb level to $\tau_{brk}$ at speed $\omega_{brk}$. With the arm's values,
$b\thinspace \omega_{brk}$ = 1e-4 N m is as large as that lift, so the total arm friction still rises monotonically with
speed; the pendulum's friction is purely viscous. The law is smooth everywhere, and it dissipates
($\tau(\omega)\thinspace \omega \ge 0$) whenever $\tau_{brk} \ge \tau_C \ge 0$ and $b \ge 0$, as here.

### Parameters

| Symbol | `config.py` | Value | Source |
|---|---|---|---|
| $m_a$, $L_a$ | `PLANT["m_arm"]`, `["l_arm"]` | 0.095 kg, 0.085 m | QUBE-Servo 2 manual, Table 2.2 [6] |
| $d_a$, $I_{a,zz}$ | `model.rod` | $L_a/2$, $m_a L_a^2/12$ | uniform rod pivoted at its end |
| $J_m$ | `PLANT["j_rotor"]` | 4.0e-6 + 0.6e-6 kg m² | rotor + hub, [6] |
| $m_p$, $L_p$ | `PLANT["m_pend"]`, `["l_pend"]` | 0.024 kg, 0.129 m | [6] |
| $d_p$, $I_{p,xx} = I_{p,yy}$, $I_{p,zz}$ | `model.rod` | $L_p/2$, $m_p L_p^2/12$, 0 | uniform thin rod pivoted at its end |
| $b$ arm, pendulum | `FRICTION_*["viscous"]` | 1e-3, 5e-5 N m s/rad | Quanser parameter file [7] |
| $\tau_C$, $\tau_{brk}$ arm | `FRICTION_ARM` | 1.02e-4, 2.03e-4 N m | Quanser motor friction test [5] |
| $\tau_C$, $\tau_{brk}$ pendulum | `FRICTION_PEND` | 0, 0 | no published value |
| $\omega_{brk}$ | `w_breakaway` | 0.1 rad/s | not published; Simscape default [4] |
| $g$ | `G` | 9.81 m/s² | as in [7] |

Two choices settle conflicts between Quanser's own sources. The arm is a rod pivoted at its end
($m_a L_a^2/3 = 2.29\times10^{-4}$ kg m² about the motor axis), as the manual's geometry [6] and the current
parameter file [7] state; the 2014 workbook's printed matrices [9] are reproduced only with $m_a L_a^2/12$, the
formula for a rod pivoted at its centre. Friction values in circulation differ by up to 300× (arm) and 500×
(pendulum); the set above is Quanser's current file plus its own motor measurement.

### Assumptions

- Rigid bodies; uniform rods; the pendulum has no inertia about its own long axis.
- A run can change the simulated pendulum alone: any value above, or the motor's strength `PLANT["motor"]`, a factor
  on the torque that reaches the arm (1 here). The controllers and the EKF then keep the values above.
- Torque input: the motor's electrical dynamics and back-EMF are not modelled, so zero torque means a freely
  spinning motor. On the real rig, 0 V shorts the motor and brakes the arm (about 2.1e-4 N m s/rad).
- The plant itself has no torque limit. Every controller's torque is capped at `MAX_TORQUE` = 0.05 N m, about
  what the motor gives at 10 V ($k_t \cdot 10\thinspace \text{V}/R_m$), so all controllers compete under the same rule;
  an open-loop torque is kept within the same cap.
- Quanser's 2016 product sheet [10] gives the pendulum as 9.5 cm pivot-to-tip, against 0.129 m in the
  manual [6]; Quanser's parameter file [7] uses 0.129 m, as here.

## 2. Numerical integration and the energy checks

The torque is held constant over each sample period of 1 ms (`DT`, zero-order hold), as a digital controller
would apply it; the hold is part of the simulated system. Within each period the state is integrated with the
classical Runge–Kutta 4 method [8] in `RK4_SUBSTEPS` = 4 steps of 0.25 ms. `DT` is therefore a physical
setting and the RK4 step a numerical one: refining the RK4 step leaves the held torque unchanged.

The energy check rests on an exact identity. Multiplying Lagrange's equations by $\dot q^\top$, and using that
$T$ is quadratic in $\dot q$ and $V$ depends on $q$ only, gives [3]

```math
\frac{d}{dt}(T + V) = \dot q^\top Q = u\,\dot\theta + d\,\dot\alpha - \tau_a(\dot\theta)\,\dot\theta
 - \tau_p(\dot\alpha)\,\dot\alpha .
```

`model.rk4_step` integrates the motor power $u\dot\theta$, the disturbance power $d\dot\alpha$ and the friction
power alongside the state, so $E(t) - E(0) - (\text{motor work}) - (\text{tap work}) + (\text{friction loss})$ is
zero up to RK4's truncation error. Every run
is flagged if its state stops being finite (an unstable closed loop can blow up; the plots then end there) or
if this residual exceeds `ENERGY_TOL` = 1e-6 J. A flag does not stop anything: the run is saved, and the flag is
shown in words beside its charts and counted among its numbers. With friction off and $u = 0$ this
is the classic check that energy is conserved. With friction and torque on, it also catches a sign error in
how $u$ or the friction torques enter the equations of motion. It cannot catch a sign error inside the
friction law itself, because that changes the equations and the integrated power together. A second check
covers that case: the friction loss must never decrease, since each RK4 increment of it is a positive
combination of $\tau(\omega)\thinspace \omega \ge 0$ terms.

## 3. PID control

Two PIDs, summed: one holds the pendulum upright, the other holds the arm at its reference $\theta_{ref}$, 0 unless
a run steps it (`config.REFERENCE`). Every 1 ms (`DT`)
the controller reads the state and sets a torque that is held until the next sample:

```math
\begin{aligned}
e_k &= \mathrm{wrap}(\pi - \alpha_k),\qquad e_{a,k} = \mathrm{wrap}(\theta_{ref,k} - \theta_k)\qquad \in [-\pi, \pi),
\\ v_k &= K_p\, e_k - K_d\, \dot\alpha_k + K_{p,a}\, e_{a,k} - K_{d,a}\, \dot\theta_k + I_k,
 \qquad u_k = \mathrm{sat}_{u_{max}}(v_k),
\\ I_{k+1} &= I_k + (K_i\, e_k + K_{i,a}\, e_{a,k})\,\Delta t
 \quad\text{unless } u_k \text{ is capped and that increment would push it further into the cap.}
\end{aligned}
```

$I$ is the integral term of both loops in one state, in N m; below the cap it equals
$K_i \sum e\thinspace \Delta t + K_{i,a} \sum e_a\thinspace \Delta t$ exactly.

With the arm gains at 0 this is the pendulum-only PID. The arm error is wrapped too, so a whole turn of the arm
counts as none.

- The error is measured from upright and wrapped, so the controller always takes the shorter way up. It is
  Quanser's balance angle, $\alpha \bmod 2\pi - \pi$ [9, Rotary Pendulum Modeling lab, eq. (1.1)], with the sign
  flipped so that $e$ = setpoint − measurement. The two differ only hanging straight down, where the wraps
  break the tie in opposite directions: here $e = -\pi$, while the flipped Quanser angle is $+\pi$.
- The D terms act on the measured rates $\dot\alpha$, $\dot\theta$ rather than on the errors' derivatives, i.e.
  setpoint weight $\gamma = 0$ in [11, eq. (11.15)]. For the pendulum the two agree except at the wrap's $2\pi$
  jump, where $\dot e$ would be an impulse.
- The integral is the forward-Euler sum of the standard computer implementation [11, eq. (11.17)],
  [12, eq. (13.7)]. Against windup it uses conditional integration [12, §3.5]: while the torque sits at the cap,
  increments that would push it further are dropped. Back-calculation [11, §11.4] is not used: with
  integral gains ≈ 0, as the tuned ones are, nothing pulls its integrator back, and it keeps a stuck torque offset.
- The controller reads the exact simulated state: no encoder quantization, noise or rate filter.
- The torque is capped at $u_{max}$ = `MAX_TORQUE` = 0.050 N m, what the real motor delivers at the recommended
  10 V (0.075 N m at its 15 V maximum) [6, §2.2.4 and Table 2.2].
- The gains are set by hand or by `tune.py` in `config.PID_GAINS` ($K_p$ in N m/rad, $K_i$ in N m/(rad s), $K_d$ in
  N m s/rad; the arm gains `*_arm` in the same units). Quanser's own pendulum controllers sample at 500 Hz [13];
  here `DT` is 1 ms.

## 4. Gain tuning by optimization

**The problem.** From each start $i$ (pendulum at rest at $\alpha_0$, arm at 0) the closed loop is simulated for
a horizon $T$ = 3 s with exactly the plant, RK4 sub-steps, held torque and PID formula of the simulation
(`control.pid_step` serves both). The tuner minimizes

```math
J = \sum_i \sum_k \left[ \left(\frac{e_k}{e_{max}}\right)^2 + \left(\frac{e_{a,k}}{\theta_{max}}\right)^2
 + \left(\frac{u_k}{u_{max}}\right)^2 \right] \Delta t ,
```

an integral of squared errors and torque in which each term is divided by its largest acceptable value
(Bryson's rule [16]): $e_{max}$ = 5°, $\theta_{max}$ = 30°, $u_{max}$ = 0.05 N m, the real motor's limit at
10 V [6]. The tuning loop leaves out the torque cap (`TUNE["cap"]` = ∞), because IPOPT fails with the cap in
the loop: gains that drop the pendulum give a high but nearly flat cost (a dropped pendulum hardly depends on
the gains), so the optimizer can stop on that plateau and report success, and between catching and dropping
the gradients become huge. Without the cap, a dropped pendulum blows the state up instead, and the resulting
NaN keeps the optimizer away. Torque is only penalized, and the tuned gains are then checked with the cap, as
the simulation runs them.

**The method.** CasADi builds the simulation symbolically, so $J$ has exact derivatives [2], and IPOPT [14]
minimizes it with a limited-memory BFGS Hessian [15]. The unknowns are the gains divided by the current
`PID_GAINS`, so all six share one scale; each is bounded to keep that gain's sign (zero allowed), since the
pendulum gains must be positive and the arm gains negative. Three things make it fast enough:

- one sample of the closed loop is compiled to C (it needs `gcc`), about 3× faster than CasADi's interpreter;
- the starts are simulated on parallel threads;
- only one side of upright is used: a start at 180° + δ mirrors one at 180° − δ, with the same cost (the plant
  and the controller are odd in $(\theta, \alpha - \pi)$; checked numerically to 13 digits).

The starts (175°, 170°, 165°, 160°) are added one at a time, each stage starting from the previous one's gains:
the hand-tuned first guess could not even start on the full set, as it drops the pendulum from 160°.

## 5. Swing-up by energy control

A PID only holds the pendulum near upright; from hanging down it has to be swung up first. The swing-up follows
Åström & Furuta [17]: pump energy into the pendulum until it has exactly what it needs to reach upright, then
hand over to the PID of section 3 (`control.swing_up`, settings `config.SWING_UP`). The pendulum's energy about
its pivot is

```math
E = \tfrac12 J_{pivot}\,\dot\alpha^2 + m_p g d_p (1 - \cos\alpha),\qquad J_{pivot} = I_{p,xx} + m_p d_p^2 ,
```

0 hanging at rest and $E_{up} = 2 m_p g d_p$ = 30.4 mJ upright. From the pendulum row of the equations of motion,
the arm drives it as $\dot E = -m_p L_a d_p \cos\alpha\thinspace \dot\alpha\thinspace \ddot\theta$ plus terms in the arm's speed. A
torque that accelerates the arm against the sign of $\cos\alpha\thinspace \dot\alpha$ therefore adds energy:

```math
u = -\mathrm{sat}_{u_{max}}\!\big(k\,(E_{up} - E)\,\mathrm{sign}(\dot\alpha\cos\alpha)\big).
```

- **Torque form.** [17] commands the arm's acceleration; here the torque itself follows the same switching
  structure. The direction of energy pumping is exact; its rate is set by $k$.
- **Saturation.** The whole controller, PID included, is capped at $u_{max}$ = `MAX_TORQUE` = 0.05 N m;
  $k$ = 50 N m/J, so the law runs mostly at the cap (bang-bang) and eases off as $E \to E_{up}$.
- **Hand-over, with hysteresis.** The PID takes over when the pendulum comes within 20° of upright, as in
  Quanser's swing-up lab [9, Swing-Up Control lab, eq. (1.6)], and hands back to the swing-up only if it falls
  beyond 45°, so a missed catch is retried. The gap matters: while catching, the PID lets the pendulum overshoot
  briefly to 28°–35° from upright, and with one 20° line that overshoot handed control back mid-catch. The
  PID's integral restarts at 0 at each hand-over.
- **From exact rest** $\dot\alpha = 0$, so the law would give no torque; $\mathrm{sign}(0)$ is taken as
  +1, so the swing-up starts by itself.

## 6. Disturbance: a tap on the pendulum

Once the swing-up has balanced the pendulum, a tap hits it: a torque pulse $d$ on the pendulum's joint lasting
20 ms from $t$ = 5 s (`config.TAP`), of a size chosen for each run. The tap is not capped, as
it is not the controller; its work $\int d\thinspace \dot\alpha\thinspace dt$ enters the energy balance of section 2.

## 7. State estimation: an EKF on the encoder angles

The rig measures only the two angles, with optical encoders of 2048 counts per revolution in quadrature [21]. A
run chooses what its controller sees: the true state, or an extended Kalman filter's estimate made from those readings
(`estimator.py`; its settings, the declarations `ekf_` of the form, `bench.Config`).

**The encoders.** A reading is each angle rounded to whole counts, $y = \Delta\thinspace \mathrm{round}([\theta, \alpha]/\Delta)$
with $\Delta = 2\pi/2048$ = 3.07e-3 rad (0.176°), zero where the model's angles are zero (a calibrated encoder).
There is no other noise: optical encoders have none to speak of.

**The filter's model.** The filter's model is the plant of section 1, with its arm friction identified from
encoder data in section 8, viscous + Coulomb ($b$ = 9.9945e-4 N m s/rad, $\tau_C$ = 1.1141e-4 N m, the sign function
smoothed over 0.01 rad/s), and its pendulum friction viscous, the plant's value. The truth keeps its Stribeck law,
so the filter never has the truth's model. Unmodelled torques are white noise $w$ on the two joints:

```math
\dot x = f(x, u, 0) + L(x)\,w, \qquad L = \begin{bmatrix} \dfrac{\partial f}{\partial u} & \dfrac{\partial f}{\partial d} \end{bmatrix},
\qquad E[w(t)\,w(s)^T] = Q_c\,\delta(t - s),
```

so $w$ enters exactly as the motor torque and a tap do, and $Q_c = \mathrm{diag}(q_{arm}, q_{pend})$ has units
(N m)² s. Its size is a compromise, chosen on a sweep from 1e-11 to 1e-7 with $R$ fixed: a larger $q$ follows a tap
faster, so the pendulum swings less far, but passes more of the encoder's steps on to the torque as chatter. The
value used, $q$ = 3e-9 per joint, is the lowest tried at which the NMPC of section 10 keeps the pendulum after a
40 mN m tap (1e-9 loses it).

**Predict** (continuous-discrete EKF [18, Alg. 10.24]). Between samples the estimate and its covariance follow

```math
\dot{\hat x} = f(\hat x, u, 0), \qquad \dot P = A P + P A^T + L Q_c L^T, \qquad A = \frac{\partial f}{\partial x}(\hat x, u, 0),
```

integrated together by the same RK4 sub-steps as the plant (section 2), with $u$ held. CasADi gives $A$ and $L$
exactly [2]. The two equations are one differential equation in $(\hat x, P)$: $A$ and $L$ are evaluated anew at
every RK4 stage, at that stage's $\hat x$.

**Update.** A reading is modelled as $y = Hx + v$, $H = [I\ \ 0]$, with $v$ white of covariance
$R = \mathrm{diag}(r_{arm}, r_{pend})$, each $\Delta^2/12$, the variance of a rounding error spread uniformly over one
count [19, §4.2]. With the innovation $\nu = y - H\hat x^-$ and its covariance $S = H P^- H^T + R$:

```math
K = P^- H^T S^{-1}, \qquad \hat x = \hat x^- + K\nu, \qquad P = (I - KH)\,P^-(I - KH)^T + K R K^T ,
```

the covariance in Joseph form [32, ch. 5], symmetric and positive definite by construction.

**Only the ratio of $Q_c$ to $R$ shapes the estimate.** Scaling $Q_c$, $R$ and $P_0$ together scales $P$ and leaves $K$,
hence $\hat x$, unchanged. $R$ is therefore held at the known rounding variance and only $Q_c$ is tuned.

**Within each 1 ms sample**, in order: read the encoders, update the estimate, run the controller on it, then
predict to the next sample with the torque it chose. The filter starts from the first reading with zero
velocities, $P_0 = \mathrm{diag}(\Delta^2/12, \Delta^2/12, 1, 1)$ (rad², rad²/s²): the angles spread uniformly over one
count, and the velocities only roughly known, since it is not told that the rig starts at rest. The first sample has
no update, since its reading is already the start: it has no innovation, so no NIS and no term in the likelihood of
section 9.

**Is the filter consistent?** Against the true state, the normalised estimation error squared
$\text{NEES} = (\hat x - x)^T P^{-1} (\hat x - x)$ should follow a $\chi^2$ distribution with 4 degrees of freedom if
$P$ is right, and the normalised innovation squared $\text{NIS} = \nu^T S^{-1} \nu$ one with 2 [20, §5.4]. Each run plots
both against their two-sided 95% bounds and prints the fraction of samples inside: diagnostics, not checks.

**Known limitation: the claimed uncertainty is too small.** The rounding error is not white: while an angle moves
slowly it repeats from sample to sample, a deterministic sawtooth [19, App. E]. The filter counts each repeat as
new information; on a still pendulum with no process noise its std after $n$ identical readings falls as
$1/\sqrt n$, while the exact one stays at $\Delta/\sqrt{12}$. While balancing, the pendulum angle's true RMS error is
about twice what $P$ claims. The controllers use only $\hat x$, so this shows in NEES, NIS and the likelihood of
section 9, not in the control. A larger $R$ with $Q_c$ scaled alike would correct the claim for the angles at the
same estimates, but overstate the velocities'.

**Optional: a push state.** The switch "Estimate disturbance", with its time constant $\tau$ and its standard deviation
`std`, adds an unknown torque $d$ on the pendulum's joint as a fifth state, a first-order Gauss-Markov process
$\dot d = -d/\tau + w_d$ [31] of stationary standard deviation `std` (so $w_d$ has intensity
$2\thinspace \mathrm{std}^2/\tau$): the disturbance augmentation of offset-free estimation [25, §1.5, §5.5] with a
disturbance that fades rather than a random walk. It starts at $\hat d(0) = 0$ with its stationary variance,
$P_{dd}(0) = \mathrm{std}^2$. It is off. With an earlier update, which conditioned on the reading's
count interval instead of using $R$, no setting worked for both controllers. With the update above the NMPC keeps the
pendulum, at the price of noisier rates and torque: the filter also finds pushes where there are none (`FINDINGS.md`,
2026-12-25). The NMPC can use the estimate (section 10).

**Optional: the pendulum's length.** The switch "Estimate length factor", with its initial standard deviation `std` and
its angle `hold`, adds a factor $s$ on the pendulum's length as the last state. The length is $s L_p$ at the same mass,
so in section 1 $d_p$ becomes $s\thinspace d_p$, and $I_{p,xx} = I_{p,yy}$ become $s^2$ times their value. $s$ is a
constant, estimated by augmenting the state [32, §13.4]:

```math
\dot x = f(x, u, 0, s) + L(x, s)\,w, \qquad \dot s = 0, \qquad \hat s(0) = 1, \quad P_{ss}(0) = \mathrm{std}^2 .
```

At an equilibrium (hanging or upright, at rest, no torque) $\partial f/\partial s = 0$: the readings then say nothing
about $s$. While balancing they say little, yet their rounding error, taken for fresh noise at every sample, makes
$\hat s$ drift. Within `hold` of upright $s$ is therefore only *considered*, the Schmidt-Kalman update [33]: its row of
the gain is set to zero,

```math
K = \begin{bmatrix} K_x \\ 0 \end{bmatrix}, \qquad \begin{bmatrix} K_x \\ K_s \end{bmatrix} = P^- H^T S^{-1},
```

so $\hat s$ and its variance stay as they are, while its covariance with the other states is still updated
[33, eqs. (18)–(20)]. The predicted estimate decides: the row is zero when $|\hat\alpha^- - \pi| <$ `hold`, the
difference taken modulo a turn. The Joseph form above holds for any gain [33, eq. (4)] and needs no change. The NMPC
of section 10 then predicts with the latest $\hat s$, held over its horizon; the PID and the swing-up law do not use
it. It is off: when the motor's strength or the mass is what is wrong, the filter blames the length.

**The filter with these states.** With either switch on, predict and update are the ones above on the longer state
$z = (x, d, s)$, a state whose switch is off left out:

```math
\dot z = g(z, u) + G(z) \begin{bmatrix} w \\ w_d \end{bmatrix}, \qquad
g = \begin{bmatrix} f(x, u, d, s) \\ -d/\tau \\ 0 \end{bmatrix}, \qquad
G = \begin{bmatrix} L(x, s) & 0 \\ 0 & 1 \\ 0 & 0 \end{bmatrix},
```

```math
\dot{\hat z} = g(\hat z, u), \qquad \dot P = A P + P A^T + G W G^T, \qquad A = \frac{\partial g}{\partial z}(\hat z, u),
\qquad W = \mathrm{diag}(q_{arm},\ q_{pend},\ 2\thinspace \mathrm{std}^2/\tau)
```

with the push's `std`, and $H = [I\ \ 0]$ still picks the two angles.

## 8. Friction identification, step 1: the steady-state friction curve

`sysid.py` (settings `config.SYSID`) estimates the arm's friction from data the rig could record, its encoder
readings and the commanded torque, the way Quanser measured the real motor's friction [5].

**The idea.** The arm's equation of motion reads $J\thinspace \dot\omega = u - \tau_f(\omega) - \tau_{pend}$, with $\tau_{pend}$
the torque the pendulum exerts on the arm. Hold $u$ constant and wait: the arm settles at a constant speed and
the pendulum settles too, so arm and pendulum turn as one rigid body at constant speed, $\tau_{pend} = 0$, and

```math
u = \tau_f(\omega) .
```

Each torque level gives one point of the friction curve. Above
$\omega = \sqrt{m_p g d_p / (m_p d_p^2 + I_{p,yy})}$ = 10.7 rad/s, hanging straight down stops being stable and the
pendulum settles on a cone instead, with $\cos\alpha = m_p g d_p / ((m_p d_p^2 + I_{p,yy})\thinspace\omega^2)$ (derived from the
equations of motion of section 1); the reduction to $u = \tau_f(\omega)$ still holds there.

**The experiment.** From rest, with no controller, the torque steps through 20 log-spaced magnitudes per
direction, from 3e-4 to 3e-2 N m (steady speeds from about 0.1 to 30 rad/s), ordered from $-u_{max}$ to $+u_{max}$
as in Quanser's test [5], so that each step starts near the previous steady state. Each level is held for 20 s,
then the speed is measured over the next 10 s from the arm's encoder alone:
$\hat\omega = (y_\theta(t_2) - y_\theta(t_1))/(t_2 - t_1)$, in error by at most one count per window, 3.1e-4 rad/s.

**Checks**, printed and written in red on the figure: the energy balance of section 2, and steady state, i.e. the speeds over the
averaging window's two halves agree within their resolution.

**The fit.** Viscous + Coulomb friction, $\tau_f(\omega) = b\thinspace\omega + \tau_C\thinspace\mathrm{sign}(\omega)$, is linear in
$\theta = (b, \tau_C)$, so linear least squares gives it in closed form [23, §7.3]:

```math
\hat\theta = (\Phi^T \Phi)^{-1} \Phi^T U, \qquad \Phi = \begin{bmatrix} \hat\omega_i & \mathrm{sign}(\hat\omega_i) \end{bmatrix}_{i=1..N},
\qquad U = [u_i]_{i=1..N},
```

with the standard error estimate $\lambda (\Phi^T\Phi)^{-1}$, $\lambda = |U - \Phi\hat\theta|^2/(N-2)$ [23, App. II]. That estimate
assumes white residuals; here they are mostly model error, so the actual error can be larger.

**The model class does not contain the truth.** The simulated truth has the smooth Stribeck law of section 1.
Above about 0.4 rad/s it equals viscous + Coulomb (its Stribeck term has died out), but below that it rises to
a breakaway peak that a straight line plus a step cannot follow. Where the experiment puts its points decides
how that mismatch spreads into $\hat b$ and $\hat\tau_C$. Static least squares is the prediction-error method with a
predictor that has no dynamics, and maximum likelihood for i.i.d. Gaussian errors [23, §7.2–7.4]; step 2 will
use the transients too.

## 9. Friction identification, step 2a: the likelihood surface

Step 1 used steady states only. Step 2 uses the transients too, by maximum likelihood through the EKF of
section 7; step 2a only maps the likelihood, before any optimizer.

**The likelihood.** By the prediction-error decomposition [22, §12.1.1, eqs. (12.5)–(12.6)], the probability of
the whole record is the product of one-step predictive probabilities:

```math
p(y_{1:N} \mid \theta) = \prod_{k} p(y_k \mid y_{1:k-1}, \theta),
\qquad p(y_k \mid y_{1:k-1}) = \int p(y_k \mid x)\thinspace p(x \mid y_{1:k-1})\thinspace dx .
```

Under the EKF each factor is Gaussian, the density of the reading under the filter's prediction, so with the
innovations $\nu_k$ and their covariances $S_k$ of section 7

```math
-\log p(y_{1:N} \mid \theta) = \tfrac12 \sum_k \left[ \nu_k^T S_k^{-1} \nu_k + \log\det(2\pi S_k) \right] .
```

This inherits section 7's limitation: the rounding error is treated as white noise. The filter's Gaussian
approximation also biases such likelihoods and makes them too sharp [22, §12.3.3].

**What is estimated.** $\theta = (b, \tau_C)$: the EKF's arm friction is viscous + Coulomb, i.e. section 1's law with
breakaway = Coulomb, so that its Stribeck term vanishes; the truth keeps its Stribeck law, outside that class.
$Q_c$ stays fixed at 1e-8 (`config.LIKELIHOOD`), a value checked on a known answer (below): the truth has no
process noise, so maximum likelihood would push $Q_c$ towards 0.

**The experiment.** One open-loop record from rest (open loop, so the input is not correlated with the model
error through feedback): torque pulses of 0.5 s, each followed by 0.5 s at zero, with amplitudes uniform in
±6e-3 N m from a seeded generator, for 300 s. Only the torques and the encoder readings are kept.

**The surface.** The EKF runs over the record for each $(b, \tau_C)$ of a 7×7 grid spanning 0.5–1.5 times step 1's
$b$ and 0–2.5 times its $\tau_C$ (`config.LIKELIHOOD`), the grid points in parallel processes. A point where the
likelihood stops being finite is reported as broken. The truth here is deterministic: the
curvature of the surface says how sharp the likelihood is under the assumed $Q_c$, not how far the minimum is
from the truth.

**Known limitation: the result depends on the assumed $Q_c$.** A known-answer diagnostic (`truth_arm` in
`config.LIKELIHOOD`, which puts the truth inside the model class on purpose) puts the minimum on the grid point
nearest the truth at $Q_c$ = 1e-8, but on $\tau_C$ 82% too high at 1e-7 ($b$ still right). With the real, Stribeck truth
it is again the nearest grid point at 1e-8. The grid is coarse, $\tau_C$ in steps of 46% of its true value, and
nothing in the record alone says which $Q_c$ to assume, so step 1 remains the estimate to trust.

## 10. Nonlinear MPC

One law swings the pendulum up from hanging rest and balances it, with no switching (`nmpc.controller`; its OCP and its
solvers, `nmpc.py`; its settings, the declarations `nmpc_` of the form, `bench.Config`). Every $\Delta$ = 5 ms it
solves, from the state it sees ($x$, or the EKF's $\hat x$) and the torque $u_{-1}$ it applied the sample before,

```math
\min_{u_0, \dots, u_{N-1}} \;\Delta \sum_{k=0}^{N-1} \left[ q_\alpha\, 2(1 + \cos\alpha_k) + q_\theta\, 2(1 - \cos(\theta_k - \theta_{ref,k}))
+ q_{\dot\alpha}\, \dot\alpha_k^2 + q_{\dot\theta}\, \dot\theta_k^2 + r\, u_k^2 + r_\Delta (u_k - u_{k-1})^2 \right]
+ \beta\, V_f(x_N, u_{N-1})
```

```math
\begin{aligned}
\text{s.t.}\quad & x_0 = x,\qquad x_{k+1} = F(x_k, u_k), \\
& u_{min} \le u_k \le u_{max}, \\
& u_k = u_{N_c-1} \;\;\text{for } k \ge N_c, \\
& \Delta u_{min} \le u_k - u_{k-1} \le \Delta u_{max} \;\;\text{for } k < N_c \quad\text{(off by default)}, \\
& y_{min} \le y_k \le y_{max} \;\;\text{for } 1 \le k \le N, \quad y = (\theta, \alpha) \quad\text{(off by default)}, \\
& V_f(x_N, u_{N-1}) \le c \quad\text{(off by default)},
\end{aligned}
```

and applies $u_0$ for the next 5 ms; the plant and the EKF keep their 1 ms step.

- **Sample period.** 20–40× the closed-loop bandwidth [28], the bandwidth about twice the upright pendulum's
  unstable pole, 12.9 rad/s [29], gives 6–12 ms; 5 ms, the fast end, worked on a real Furuta pendulum whose
  swing-up failed above 9 ms [27].
- **Horizon** $N\Delta$ = 0.5 s ($N$ = 100). Published swing-up NMPCs predict about the whole swing-up [27]; this one
  swings up in about 0.55 s. Growing the task from balancing at 170° to swing-up from rest: 0.25 s balanced but
  left the arm unsettled, 0.5 s settled it and caught the pendulum from 150°, 120°, 90° and hanging rest.
- **Prediction model.** The equations of motion of section 1 with the EKF's friction (section 7: the arm's as
  identified in section 8), never the truth's Stribeck law. $F$ is 3 RK4 steps of 5/3 ms with $u$ held: against a
  fine-step reference, 1.5 s predictions along the energy swing-up erred by at most 0.045° (a quarter of an
  encoder count), 2 steps by 0.146°.
- **Disturbance in the prediction**, off by default, and only where the EKF estimates it (section 7). The torque on the
  pendulum's joint is then predicted as the filter expects it, $d(t + s) = \hat d\thinspace e^{-s/\tau}$ with the filter's
  $\tau$, held over each RK4 step at its value halfway through. Against the exact exponential that errs by about
  $h^2/(24 \tau^2)$ = 5e-5 of its effect, with $h$ = 5/3 ms and $\tau$ = 50 ms. Using the estimate in the controller's model is
  the usual form of offset-free MPC [25, §1.5]; there the disturbance is constant and also moves the target, here it
  fades within the horizon and the target stays. Off, the prediction has no disturbance, even if the filter estimates one.
  A new estimate every sample moves the problem away from the solution it is warm-started from: some solves of the
  swing-up then take hundreds of iterations, and the plan can move to a worse local minimum (`FINDINGS.md`,
  2026-12-25).
- **Control horizon** $N_c \le N$: only the first $N_c$ torques are free, the rest repeat the last of them [34], and
  the change penalty stops there. The default is the whole prediction horizon, $N_c = N$.
- **Input limits.** By default the ±0.05 N m that every controller shares, which they may tighten and never exceed.
- **Input rate limits**, per sample, the first one from the torque applied the sample before. Off by default. Both kinds
  of limits hold 0 between them, so repeating $u_{-1}$ meets both: they never leave a problem without a solution.
- **Output limits**, a lower and an upper one on each angle, off by default. The angles count their turns from the
  start. $x_0$ is given, so it has none. They hold for the prediction, at the shooting nodes.
  - *Hard,* they can leave a problem without a solution, and the run ends there: a plan that brakes at full torque to
    touch the limit has nothing left for the least error of the model or the estimate.
  - *Soft,* each limited output may pass its limits by a slack $\varepsilon_k \ge 0$ [25, §1.2],
    $y_{min} - \varepsilon_k \le y_k \le y_{max} + \varepsilon_k$, at the added cost
    $\Delta \sum_{k=1}^{N} (\rho_1 \varepsilon_k + \rho_2 \varepsilon_k^2)$. The linear term is an exact penalty: with $\rho_1$
    above the largest Lagrange multiplier of the hard limits divided by $\Delta$, the hard limits' solution is also a
    solution here, wherever there is one [15, Theorem 17.3]. That multiplier depends on the limits; the default
    $\rho_1$ is above those measured with the arm within ±80°, ±60°, ±45° and ±30°. $\rho_2$ is 1/(1°)², by Bryson's rule.
- **Cost.** The weights are settings: $q_\alpha$ = 131.312 and $q_\theta$ = 3.64756 rad⁻², $r$ = 400 and $r_\Delta$ = 1600
  (N m)⁻². Each is the inverse square of the largest acceptable value of what it weighs (Bryson's rule [16]), to six
  digits: $q_\alpha = 1/e_{max}^2$, $q_\theta = 1/\theta_{max}^2$, $r = 1/\bar u^2$, $r_\Delta = 1/\overline{\delta u}^2$, with the PID
  tuner's values of section 4, $e_{max}$ = 5°, $\theta_{max}$ = 30°, $\bar u$ = 0.05 N m, so both controllers chase the same
  objective. Near upright $2(1 + \cos\alpha) \approx (\alpha - \pi)^2$ and $2(1 - \cos\theta) \approx \theta^2$, yet the terms are
  periodic: a whole turn of either angle costs nothing, and no angle needs wrapping. $\overline{\delta u}$ = 0.025 N m per
  sample (the full range in about 10 ms) penalizes chatter. The weights on the squared rates, $q_{\dot\alpha}$ and
  $q_{\dot\theta}$ [s²/rad²], are 0 by default, which leaves their terms out, as in the PID tuner's cost; [27] weighs
  each rate 1/500 of the pendulum's angle.
- **Arm reference** $\theta_{ref,k}$: the present value, $\theta_{ref}(t)$, over the whole horizon, or with the preview on
  its future values, $\theta_{ref}(t + k\Delta)$. The preview is off by default, since the PID cannot look ahead either.
  The form stops at ±179°: half a turn from the reference the term's slope is 0, as the pendulum's is hanging, so at
  rest there the arm does not move.
- **Terminal cost and constraint.** By default $\beta$ = 1, the LQR's own cost to go, and no constraint: against
  $\beta$ = 0 it settles a step of the arm sooner, with less overshoot (`FINDINGS.md`, 2026-12-25). With $\beta$ = 0
  stability rests on the horizon alone being long enough [26].
  - *The LQR at the upright.* With $z = (\theta - \theta_{ref},\ \alpha - \pi,\ \dot\theta,\ \dot\alpha,\ u_{prev})$, the model
    linearized there is $z^+ = A z + B u$; the torque applied before is a state, since the cost weighs its change. To
    second order the stage cost is $z^T Q z + 2 z^T S u + R u^2$, with
    $Q = \Delta\thinspace \mathrm{diag}(q_\theta, q_\alpha, q_{\dot\theta}, q_{\dot\alpha}, r_\Delta)$,
    $S = -\Delta\thinspace r_\Delta e_5$ and $R = \Delta (r + r_\Delta)$. The discrete algebraic Riccati equation

    ```math
    P = Q + A^T P A - (A^T P B + S)(R + B^T P B)^{-1}(B^T P A + S^T)
    ```

    gives the cost from $z$ to the end of time, $z^T P z$, and the law $u = -K z$,
    $K = (R + B^T P B)^{-1}(B^T P A + S^T)$. $A$ and $B$ are the derivatives of $F$ with the viscous friction alone: the
    smoothed Coulomb torque is steep only within about 0.01 rad/s of rest. With a learnt pendulum length they stay those
    of the nominal one. With $q_\theta$ = 0 or $r_\Delta$ = 0 the arm's angle, or $u_{prev}$, enters neither the model nor the
    cost: it is left out of $z$, and $P$ is 0 there.
  - *Terminal cost.* With $s = (\sin(\theta - \theta_{ref}),\ -\sin\alpha,\ \dot\theta,\ \dot\alpha,\ u_{prev})$,

    ```math
    V_f = s^T P s + P_{11} (1 - \cos(\theta - \theta_{ref}))^2 + P_{22} (1 + \cos\alpha)^2 .
    ```

    Our own form, not a published one; [27] uses the plain quadratic. It equals $z^T P z$ to second order. It is
    periodic, as the stage cost is, so a whole turn counts as none. The two added terms, of fourth order, remove the zeros
    that the sines alone would have half a turn away: $\sin^2\phi + (1 - \cos\phi)^2 = 2(1 - \cos\phi)$ is the stage cost's
    own term.
  - *Terminal constraint* [25, §2.5.5], [35]. On the set $V_f \le c$ the law $u = -K s$ must meet the torque's limits, and
    the limits of its change where they are on. As $s^T P s \le V_f$, and the largest $a s$ on $s^T P s \le c$ is
    $\sqrt{c\thinspace a P^{-1} a^T}$, the largest such level is $c = \min_i\thinspace b_i^2 / (a_i P^{-1} a_i^T)$ over the limits
    $|a_i s| \le b_i$: $a = K$ with $b = \min(-u_{min}, u_{max})$, and $a = K + e_5^T$ with
    $b = \min(-\Delta u_{min}, \Delta u_{max})$. So every such limit must leave room on both sides of 0. The limits on the
    angles do not enter $c$. The constraint can leave a problem
    without a solution: the horizon must be long enough to reach the set.
  - *What it guarantees.* The theory asks that on the set the law lower the terminal cost by at least the stage cost,
    $\beta V_f(z^+) - \beta V_f(z) \le -\ell(z, u)$. For the linear model and $\beta$ = 1 the two are equal, so the nonlinear
    model's higher orders decide, and a factor above 1 leaves room for them [25, eqs. (2.22)–(2.24)]. That was tested at
    points of the set, not proved (`FINDINGS.md`, 2026-12-25). With $\beta$ large enough, the constraint holds without
    being asked for [25, §2.6].
- **The OCP is written once** (`nmpc.problem`), with no solver in it, and each solver takes it from there: a term of the
  cost or a constraint is stated in one place, and every solver has it.
  - *Multiple shooting* [24]: the predicted states are unknowns too, tied by the dynamics. It is written stage after
    stage. The state of stage $k$ is $(x_k, u_{k-1})$: the torque before is carried as a fifth state, so that the penalty
    and the limits on the torque's change stay inside one stage, the form a structured QP solver takes [37]. The unknowns
    $w$ are, for each stage, that state, the torque $u_k$ for $k < N_c$ and the slacks $\varepsilon_k$ for $k \ge 1$; from
    $N_c$ on a stage applies the torque it carries.
  - *The cost* is kept as a sum of squares, $\tfrac12\thinspace y^T W y + q^T w$. With
    $2(1 - \cos\phi) = \sin^2\phi + (1 - \cos\phi)^2$ each stage's is $\Delta\thinspace y_k^T W_k\thinspace y_k$,
    $y_k = (\sin(\theta - \theta_{ref}),\ 1 - \cos(\theta - \theta_{ref}),\ \sin\alpha,\ 1 + \cos\alpha,\ \dot\theta,\ \dot\alpha,\ u_k,\ u_k - u_{k-1})$;
    $\beta V_f$ and the slacks' squares are sums of squares as they stand, and $q$ holds the slacks' linear price. From
    this one expression come IPOPT's objective, the Hessian of the real-time iteration and the LQR's $Q$, $S$ and $R$
    above, which are half its second derivatives at the upright.
  - *The constraints* are $g_{min} \le g(w) \le g_{max}$, each stage's dynamics and then its limits, and
    $w_{min} \le w \le w_{max}$: the given $x_0$ and $u_{-1}$, the torque's limits, the hard limits on the angles, and
    $\varepsilon_k \ge 0$.
  - *The first initial guess:* states on a straight line to the nearest upright within the limits, at rest, torque 0
    [30], which picks the swing direction (at hanging rest the cost is flat by symmetry).
  - `tests/test_nmpc.py` holds the OCP to the formulas of this section, worked out with numpy at a random point: the
    solvers share the OCP, so comparing them cannot see a mistake in it.
- **Solvers** (`nmpc.SOLVERS`), the setting `solver`. IPOPT is the default and the reference.
  - *IPOPT* [14] solves every OCP to convergence (tolerance 1e-7) with the exact Hessian. CasADi [2] compiles the OCP's
    functions to C once (gcc, about 3 s) and caches the library in the system's temporary folder. Every OCP after the
    first starts from the previous solution shifted by one sampling time, multipliers included, with a small initial
    barrier parameter, so IPOPT warm-starts near it: about 3 iterations per OCP once the swing-up is under way.
  - *Real-time iteration* ("RTI"). Only the first OCP is solved to convergence, by IPOPT. At each later sampling instant
    the plan takes one full step of sequential quadratic programming [36, §3], from the previous plan shifted by one
    sampling time [38, Algorithm 3].
    - *The QP.* With $\bar w$ the shifted plan, $\delta w = w - \bar w$, and $y$, $g$ and their derivatives taken at
      $\bar w$,

      ```math
      \begin{aligned}
      \min_{\delta w} \;& \tfrac12\, \delta w^T H\, \delta w + (J^T W y + q)^T \delta w \\
      \text{s.t.}\;& g_{min} \le g + \frac{\partial g}{\partial w}\, \delta w \le g_{max}, \qquad
      w_{min} \le \bar w + \delta w \le w_{max} .
      \end{aligned}
      ```

      CasADi derives it from the OCP, so every term and constraint of the OCP is in it.
    - *The Hessian* is the Gauss-Newton one [36, §2.2], $H = J^T W J$ with $J = \partial y / \partial w$, which the cost
      allows as a sum of squares. The gradient is exact, so the iteration, repeated on one OCP, can only end at a point
      that meets the OCP's first-order conditions: `tests/test_nmpc.py` holds it to IPOPT's optimum.
    - *What that Hessian leaves out* is the curvature of the constraints. Only the terminal constraint has any: it is
      the one inequality that is nonlinear in $w$, and it is taken as every other constraint, with no rule of its own.
      Where it was active, its multiplier 1.4 to 1.6 times $\beta$, the step repeated on one OCP moved away from
      IPOPT's plan: its contraction rate there, the spectral radius of $I - H_r^{-1} L_r$ with $L$ the exact Hessian of
      the Lagrangian and both reduced to the null space of the active constraints, was 1.3 to 1.6, and 0.4 to 0.7 with
      the constraint's curvature times its multiplier added to $H$. Where the terminal constraint was not active, the
      iteration converged. In five closed loops with the terminal constraint no OCP failed; the cost was within 0.4 %
      of IPOPT's in four of them and 1.6 % above it in one (`FINDINGS.md`, 2026-12-26).
    - *The solver of the QP* is a setting, one of CasADi's by its name. The default is HPIPM [37], an interior-point
      method whose cost grows linearly with $N$; it is given the stages' sizes. qpOASES, an active-set method, ends at
      the same plans, about 50 times slower at $N$ = 50 (`tests/test_nmpc.py`).
    - *No split.* In [36] most of the work is done before the state is known. Here all of it is done at the sampling
      instant, so the reference and the state in the QP are the present ones.
    - *It follows one local optimum:* a single step does not leave a poor plan that the first OCP found, where IPOPT
      sometimes does. With $\beta$ = 1 and the pendulum starting at rest at 90° it balances the pendulum and never brings
      the arm back (`FINDINGS.md`, 2026-12-26).
    - *It takes each step whole:* there is no line search. With the pendulum 15 % shorter than the model's, and in one
      run of three after a tap with the torque within -20 and 50 mN m, the steps grew from one sampling instant to the
      next until the plan was no longer finite, where IPOPT went on (`FINDINGS.md`, 2026-12-26).
- **Failures.** An OCP that is not solved is reported as a failed check with its solver's status; from then on the
  controller gives NaN, so the run blows up there and is plotted up to that moment.
- **CPU time** on a laptop, one core, with the EKF, for one OCP after the first, the solver's whole call with what it
  keeps for the next start: with IPOPT 6.9 ms on average and up to 24 ms, with the real-time iteration 1.4 and up to
  3.3 ms, the median of five runs. In a single run 1 to 2 % of the latter still take over 5 ms. With constraints active
  the real-time iteration took 1.7 to 2.6 ms on average in four cases, and up to 0.6 % of those medians were over 5 ms.
  Written once, in stage form, the OCP takes 7 to 8 % more of that time than one written for each solver did
  (`FINDINGS.md`, 2026-12-26). The first OCP, IPOPT's in both, takes about 0.1 s from hanging rest.

## References

1. B. S. Cazzolato, Z. Prime, "On the dynamics of the Furuta pendulum", *Journal of Control Science and
   Engineering*, vol. 2011, art. 528341, 2011. doi:10.1155/2011/528341
2. J. A. E. Andersson, J. Gillis, G. Horn, J. B. Rawlings, M. Diehl, "CasADi: a software framework for
   nonlinear optimization and optimal control", *Mathematical Programming Computation* 11(1), 1–36, 2019.
3. H. Goldstein, C. Poole, J. Safko, *Classical Mechanics*, 3rd ed., Addison-Wesley, 2002, ch. 1, 2, 4, 5.
4. MathWorks, "Rotational Friction", Simscape block documentation, R2024b. Cites B. Armstrong,
   C. Canudas de Wit, "Friction modeling and compensation", *The Control Handbook*, CRC Press, 1995.
5. M. Lévis, "Leveraging the Simulink Simscape to model the QUBE-Servo 2 with friction", Quanser blog,
   12 July 2021.
6. Quanser, *QUBE-Servo 2 User Manual*, v1.0, 2016, Table 2.2.
7. Quanser, `qube3_rotpen_param.m`, Quanser_Academic_Resources (GitHub, branch dev-windows),
   `6_teaching/1_Controls/Qube_Servo_3/sp6_pendulum_control/1b_lqr_control/hardware/matlab/`.
8. E. Hairer, S. P. Nørsett, G. Wanner, *Solving Ordinary Differential Equations I: Nonstiff Problems*,
   2nd ed., Springer, 1993, §II.1.
9. J. Apkarian, M. Lévis, *Student Workbook: QUBE-Servo Experiment for MATLAB/Simulink Users*, v2.0, Quanser,
   2014: State Space Modeling lab, eqs. (1.1)–(1.2); Rotary Pendulum Modeling lab, eq. (1.1); Swing-Up Control
   lab, eq. (1.6); Optimal LQR Control lab.
10. Quanser, *QUBE-Servo 2 Product Information Sheet*, v1.0, 2016.
11. K. J. Åström, R. M. Murray, *Feedback Systems: An Introduction for Scientists and Engineers*, 2nd ed.,
    Princeton University Press, 2021. Section and equation numbers from the authors' electronic edition, PID
    chapter v3.0j (2019): §11.5, eqs. (11.15) and (11.17).
12. K. J. Åström, T. Hägglund, *Advanced PID Control*, ISA, 2006: §3.5 (conditional integration, pp. 84–85);
    §13.3, eq. (13.7).
13. Quanser, Quanser_Academic_Resources (GitHub, branch dev-windows): the Qube-Servo 3 pendulum control models
    in `6_teaching/1_Controls/Qube_Servo_3/sp6_pendulum_control/` (fixed step 0.002 s), and
    *0_libraries/python/pal/products/qube.py* (class `QubeServo2`, default 500 Hz).
14. A. Wächter, L. T. Biegler, "On the implementation of an interior-point filter line-search algorithm for
    large-scale nonlinear programming", *Mathematical Programming* 106(1), 25–57, 2006.
15. J. Nocedal, S. J. Wright, *Numerical Optimization*, 2nd ed., Springer, 2006, §7.2; §17.2, Theorem 17.3,
    eq. (17.23) (the exact penalty).
16. A. E. Bryson, Y.-C. Ho, *Applied Optimal Control*, Hemisphere, 1975 (the rule of choosing quadratic-cost
    weights as 1/(largest acceptable value)²; page not verified).
17. K. J. Åström, K. Furuta, "Swinging up a pendulum by energy control", *Automatica* 36(2), 287–295, 2000.
18. S. Särkkä, A. Solin, *Applied Stochastic Differential Equations*, Cambridge University Press, 2019, §10.7,
    Algorithm 10.24 (continuous-discrete EKF).
19. B. Widrow, I. Kollár, *Quantization Noise*, Cambridge University Press, 2008: §4.2 (the uniform noise
    model), §4.3 (Quantizing Theorems I and II), Appendix E (the error conditioned on the input).
20. Y. Bar-Shalom, X. R. Li, T. Kirubarajan, *Estimation with Applications to Tracking and Navigation*, Wiley,
    2001, §5.4 (consistency of state estimators: NEES and NIS).
21. Quanser, *QUBE-Servo 2 Product Information Sheet*, 2017, "Device Specifications"; Quanser, *Qube-Servo 3
    User Manual*, v1.1, 2024, §2.2.2 and Table 2.2 (the same encoders).
22. S. Särkkä, *Bayesian Filtering and Smoothing*, Cambridge University Press, 2013: §12.1.1,
    eqs. (12.5)–(12.6) (the prediction-error decomposition of the likelihood); §12.3.3 (bias of Gaussian-filter
    likelihoods).
23. L. Ljung, *System Identification: Theory for the User*, 2nd ed., Prentice Hall, 1999: §7.2–7.4 (prediction-error
    methods, linear regression and least squares, p. 203; maximum likelihood, p. 212), Appendix II (pp. 543, 551).
24. H. G. Bock, K. J. Plitt, "A multiple shooting algorithm for direct solution of optimal control problems",
    *IFAC Proceedings Volumes* 17(2), 1603–1608, 1984.
25. J. B. Rawlings, D. Q. Mayne, M. M. Diehl, *Model Predictive Control: Theory, Computation, and Design*, 2nd ed.,
    Nob Hill Publishing, 2017: §1.2 (soft constraints), §1.5 and §5.5 (disturbance models, offset-free estimation),
    §2.5.5 and §2.6 (terminal cost and set).
26. L. Grüne, "NMPC without terminal constraints", *IFAC Proceedings Volumes* 45(17), 1–13, 2012.
    doi:10.3182/20120823-5-NL-3013.00030
27. H. Homburger, J. Frey, S. Wirtensohn, M. Diehl, J. Reuter, "Millisecond NMPC for swing-up and stabilization of
    the Furuta pendulum in real world", *IEEE Transactions on Control Systems Technology*, 2025.
    doi:10.1109/TCST.2025.3616367
28. G. F. Franklin, J. D. Powell, M. L. Workman, *Digital Control of Dynamic Systems*, 3rd ed., Addison-Wesley, 1998:
    the chapter on sample-rate selection.
29. G. Stein, "Respect the unstable", *IEEE Control Systems Magazine* 23(4), 12–25, 2003.
30. J. T. Betts, *Practical Methods for Optimal Control and Estimation Using Nonlinear Programming*, 2nd ed., SIAM,
    2010 (initial guesses by interpolation between the boundary conditions).
31. R. A. Singer, "Estimating optimal tracking filter performance for manned maneuvering targets", *IEEE
    Transactions on Aerospace and Electronic Systems* AES-6(4), 473–483, 1970.
32. D. Simon, *Optimal State Estimation*, Wiley, 2006, ch. 5 (the Joseph form of the covariance update); §13.4
    (parameter estimation).
33. R. Zanetti, C. D'Souza, "Recursive implementations of the Schmidt-Kalman 'consider' filter", *The Journal of the
    Astronautical Sciences* 60(3–4), 672–685, 2013. doi:10.1007/s40295-015-0068-7. Equation numbers as in the authors'
    copy. The filter is S. F. Schmidt's, "Application of state-space methods to navigation problems", *Advances in
    Control Systems* 3, 293–340, 1966, as cited there.
34. MathWorks, *Model Predictive Control Toolbox*, "Choose Sample Time and Horizons" and the `mpc` reference (the control
    horizon: the number of moves optimized, 1 to the prediction horizon, the input held after them). Read as quoted by
    a web search, not on the page.
35. H. Chen, F. Allgöwer, "A quasi-infinite horizon nonlinear model predictive control scheme with guaranteed
    stability", *Automatica* 34(10), 1205–1217, 1998. doi:10.1016/S0005-1098(98)00073-9
36. M. Diehl, H. G. Bock, J. P. Schlöder, "A real-time iteration scheme for nonlinear optimization in optimal feedback
    control", *SIAM Journal on Control and Optimization* 43(5), 1714–1736, 2005. doi:10.1137/S0363012902400713
37. G. Frison, M. Diehl, "HPIPM: a high-performance quadratic programming framework for model predictive control",
    *IFAC-PapersOnLine* 53(2), 6563–6569, 2020. doi:10.1016/j.ifacol.2020.12.073
38. S. Gros, M. Zanon, R. Quirynen, A. Bemporad, M. Diehl, "From linear to nonlinear MPC: bridging the gap via the
    real-time iteration", *International Journal of Control* 93(1), 62–80, 2020. doi:10.1080/00207179.2016.1222553
