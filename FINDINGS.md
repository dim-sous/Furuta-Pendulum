# Findings

Our log: exercises that came out of the simulations (the answers are yours), then the results and
investigations of each step, with the conditions they were measured under.

# Exercises

## 1. RK4's energy error spikes at the bottom of each swing

**Observation.** In `frictionless_release` (released from rest at $\alpha_0 = 175°$, friction off, RK4 step
0.25 ms), the energy error $E(t) - E(0)$ in the bottom panel of `results/open_loop/frictionless_release.png` peaks every
time the pendulum passes through the bottom of its swing, never at the top. Checked on the run: every peak is at
a bottom crossing ($t$ = 0.37, 1.12, 1.87 s, …). The pattern was the same with the earlier 1 ms step, about
250× larger.

**Question.** Why there?

### Part 1: where RK4 makes its error

**The fact you need.** One RK4 step matches the true solution's Taylor expansion up to the $\Delta t^4$ term. So
the error it makes in one step is of order $\Delta t^5$, and its size depends on the 5th time derivative of the
motion (more exactly, on terms of the same kind). Put simply: each step fits a 4th-degree polynomial in time to
the next 0.25 ms of motion, and the error is whatever that polynomial can't follow.

**Task.** In `results/open_loop/frictionless_release.png`, pendulum rate panel ($\dot\alpha$):

1. Read the pendulum rate $\dot\alpha$ at the bottom of a swing and at the moment of release.
2. Convert each to degrees turned in one 0.25 ms RK4 step.
3. From that, say where in the swing the motion's high derivatives are largest, and so where RK4 makes most of
   its error.

**Your answer.**

### Part 2: why the error cancels (after Part 1)

The error doesn't pile up like a staircase. It rises into each pass through the bottom and falls almost all the
way back on the way out. Why does it cancel?

**Your answer.**

## 2. With all gains at 1, the PID blows up within 20 ms

**Observation.** `pid_near_upright` ($\alpha_0 = 170°$, $K_p = K_i = K_d = 1$, sample period 1 ms): the torque
flips sign at every sample and grows about 2.4× per sample, 0.18, −0.39, 0.98, −2.3, 5.7, −13.7 N m, … The state
stops being finite at $t$ = 0.018 s. `pid_from_rest` blows up by $t$ = 0.015 s.

**Question.** Why?

### Part 1: read the signal

A sampled signal that flips sign every sample and grows by a constant factor: where is the closed-loop pole that
produces it, in the z-plane?

**Your answer.**

### Part 2: find the culprit

**The fact you need.** Linearized about upright (friction off, from `model.py`), the pendulum obeys
$\ddot\alpha = 167.7\,(\alpha - \pi) + 3571.5\,u$, with $u$ in N m.

**Task.** Keep only the D term: $u_k = -K_d\,\dot\alpha_k$, held for one sample of $\Delta t$ = 1 ms. Over one
sample, how does $\dot\alpha_{k+1}$ relate to $\dot\alpha_k$ (ignore the small gravity term)? For which $K_d$ does
that stay bounded? Compare with $K_d = 1$.

**Your answer.**

### Part 3: whose fault is it?

Is the blow-up a property of the plant, of the PID, or of sampling it every 1 ms? What would the same three
gains do to this fast oscillation in continuous time?

**Your answer.**

## 3. How good are the tuned gains? Five checks of the auto-tuner

**Conditions** (2026-11-07). Tuned gains from `tune.py` with `config.TUNE` as committed on `feat/pid-autotune`
(starts 175°, 170°, 165°, 160°; horizon 3 s; maxima 5°, 30°, 0.05 N m), compared with the hand-tuned gains.
`DT` = 1 ms, 4 RK4 sub-steps, friction on, 10 s runs from rest with the arm at 0 unless stated.

| | $K_p$ | $K_i$ | $K_d$ |
|---|---|---|---|
| tuned, pendulum / arm | 0.673 / −0.0739 | 0 / −0.000454 | 0.0450 / −0.0302 |
| hand, pendulum / arm | 0.1 / −0.005 | 0.3 / −0.005 | 0.0054 / −0.002 |

**Not reproducible from the repo:** the checks ran as throwaway scripts that were not kept.

| Check | Tuned | Hand-tuned |
|---|---|---|
| 1. Multi-start: tuning from 7 first guesses (hand ×1, ×0.5, ×2, 4 random within ×1/3–×3) | 4 reach the same gains, J = 2.8385 to 5 digits; 3 stop at once (their guess blows up from 175°, so the cost is NaN) | |
| 2. Catch region at rest, 1° steps | 146°–180° (and mirror) | 162°–180° |
| 2. Kicks at 180° and 170°: $\dot\alpha_0$ = 400°/s, $\theta_0$ = 180° | caught | blows up |
| 2. Kicks: $\theta_0$ = 360°, $\dot\theta_0$ = 1000°/s | blows up | blows up |
| 3. Upright, linearized sampled loop, friction off: max \|eigenvalue\|, Ms | 1.000000 (two integrator modes, below), 1.17 | 1.000000, 314 (poles −0.022 ± 12.5j s⁻¹) |
| 3. Same, friction on (its slope at zero speed) | stable apart from those modes, Ms 1.17 | **unstable**: real pole at +1.21 s⁻¹ |
| 4. Mismatch: masses ×0.7 / ×1.3, pendulum 9.5 cm (product sheet), friction ×0.3 / ×3; caught from 170 / 160 / 150°? | all but one case (150° with the pendulum 10% longer) | fails in most |
| 5. Settling, starts 175°–160° (last time outside 1°) | pendulum 0.16–0.32 s, arm 0.7–0.9 s | 175°–165°: pendulum 1–2 s, arm ~10 s or never; 160° blows up |
| 5. Peak torque, starts 175°–160° | 0.06–0.24 N m | 175°–165°: 0.009–0.026 N m |

The two integrator modes of the tuned loop: the pendulum's $K_i \approx 0$ leaves its integrator unused (an
eigenvalue at exactly 1), and the arm's $K_i$ = −0.000454 gives a time constant of about 170 s.

### Part 1: the short horizon

The tuner drove the pendulum's $K_i$ to 0 and the arm's to almost 0. What does integral action buy, and over
what time? Why would a 3 s horizon not reward it?

**Your answer.**

### Part 2: stable in simulation, unstable on paper

Linearized with friction, the hand-tuned loop has a pole at +1.21 s⁻¹, yet in simulation it holds the
pendulum, with the arm hunting ±1.5°. How can both be true? Hint: over what range of arm speeds is the
zero-speed friction slope valid?

**Your answer.**

## 4. Why no Q_c makes the EKF's angles consistent

**Conditions** (2026-11-07). The EKF of METHODS.md section 7, on `pid_near_upright_ekf`. At every Q_c tried,
up to 10⁴ times the first guess, the angles' normalised error stays near 1.9. It should be 1.

**Worked through in dialogue.**
1. *What the encoder reports.* Whole counts of 0.176°; between two slit edges the reading does not change.
   While the pendulum balances it moves by less than a count, so the reading repeats, and so does its error:
   −0.03°, −0.05°, −0.04°, … The errors are not independent from sample to sample, as the filter assumes;
   knowing one tells you roughly the next.
2. *What the filter believes.* After 100 identical readings it believes it has averaged 100 independent errors,
   so it thinks its uncertainty in α is about 10 times smaller (√100) than it really is. It is overconfident.
3. *Why Q_c cannot fix it.* R is the only measurement-noise model, and all four of its entries compare errors
   at the same sample k: the variances on the diagonal and the cross-correlation of θ and α off it. There is no
   entry for E[v(k) v(k−1)]: the filter takes it as zero. Raising Q_c makes the filter trust the model less
   and the readings more, but it still treats each reading's error as fresh. Following readings that move in
   0.176° steps also makes the rates noisier: the α̇ RMS error rises from 1.0 to 10.7°/s.
4. *Where a time correlation can live.* Only the state crosses from one sample to the next, through the predict
   step. So the encoder errors must become states, x = [θ, α, θ̇, α̇, v_θ, v_α], each with a model of how it
   carries over: coloured measurement noise (Bryson & Henrikson 1968).
5. *Can the filter tell an angle from its error?* Only through their different dynamics.
   - **Arm.** World A has the arm at 10° with error 0°; world B has it at 0° with error +10°. Both read 10°.
     θ appears nowhere in the dynamics (only θ̇ and θ̈ do), so both worlds move the same, B always 10°
     behind. B then reads (θ_A − 10°) + 10° = θ_A, identical forever. The split between θ and a slowly
     drifting v_θ is unobservable: the arm's error state must forget quickly, or θ̂ drifts with nothing to
     pull it back.
   - **Pendulum.** At 175° with error 0° gravity pulls it over, since its torque is proportional to sin α.
     At exactly 180° with error −5° it stays, for a while. The readings diverge, so the split is
     observable through gravity.

**Open question.** How quickly does the encoder error forget its past value? Does that depend on anything?

**Answer (worked through together).** The error is a sawtooth in the angle: within each count it slides from
+Δ/2 to −Δ/2. It depends only on where the angle sits inside its count. In one sample the angle moves ω·DT.
- Balanced, about 2°/s: 0.002° per sample, so about 90 samples (90 ms) share nearly the same error.
- Above Δ/DT = 176°/s: every sample lands in a new count, so the errors are nearly unrelated, close to white.
  This is also the smallest nonzero speed a plain finite difference can report.

So the error forgets its past in about Δ/ω, the time to cross one count: never at rest, about 90 ms balanced,
within a sample while swinging. One fixed rate of forgetting cannot fit every regime. This is the main design
decision for the error states.

---

# Log

Results and investigations, newest last, each with the conditions it was measured under. Figures and videos are
in `results/<controller>/` (regenerated by `run.py`).

## 2026-11-01 · Model verification and the open-loop experiments

Conditions: as merged in PR #1; `DT` = 1 ms, 4 RK4 sub-steps.

- Equations of motion: at 2000 random states and torques, the accelerations from `model.py` match
  Cazzolato & Prime's eq. (19) [1], coded independently in a one-off script (not kept in the repo), to a
  relative difference of 1e-13 (machine precision), with friction on and off.
- Signs: a positive torque step turns the arm counter-clockwise ($\theta$ up) while the pendulum lags
  ($\alpha < 0$), as in [1], Fig. 2(d).
- Integration: halving the RK4 step shrinks the energy-balance residual 15–21× (4th order predicts 16×). At
  the 0.25 ms step, every open-loop run agrees with a 16× finer step to within 1.2e-7 rad in the angles and
  4.5e-7 rad/s in the rates, far below what the plots can show. With friction the trajectories converge
  irregularly until the step resolves the steep Coulomb band $|\dot\theta| < \omega_C$ at the arm's reversals.
  Changing `DT` instead changes the held torque, i.e. the sampled system itself, so it is not an accuracy
  setting.

Small-swing frequency about hanging down, with the arm free (from the linearised model): **2.061 Hz**. With
the arm clamped it would be 1.700 Hz; a free arm recoils as the pendulum swings, which lowers the pendulum's
effective inertia from $I_{p,xx} + m_p d_p^2$ to $M_{22} - M_{12}^2/M_{11}$.

| Experiment | $\theta_0$, $\alpha_0$ | Torque | Friction | Motor work [J] | Friction loss [J] | Balance residual [J] |
|---|---|---|---|---|---|---|
| frictionless release | 0°, 175° | 0 | off | 0 | 0 | 6.2e-13 |
| release near upright | 0°, 175° | 0 | on | 0 | 3.031e-2 | 4.8e-13 |
| release horizontal | 0°, 90° | 0 | on | 0 | 1.519e-2 | 8.2e-14 |
| torque pulse | 0°, 0° | 0.02 N m for 0.1 s at t = 0.5 s | on | 6.033e-3 | 6.033e-3 | 1.9e-14 |
| resonant pumping | 0°, 0° | 0.004 sin(2π·2.06 t) N m | on | 5.532e-2 | 5.352e-2 | 1.8e-13 |

**Frictionless release** ([video](results/open_loop/frictionless_release.mp4)). The pendulum falls from 5° off
upright, swings through the bottom to −175° and back, periodically, while the arm twists between −15° and
+18° in reaction. Energy stays at 1.5128e-2 J to within 6.2e-13 J. The small error that remains is RK4's:
spikes during the fast passages through the bottom and a slow drift, because RK4 does not conserve energy
exactly.

![frictionless release](results/open_loop/frictionless_release.png)

**Release near upright** ([video](results/open_loop/release_near_upright.mp4)). Same start with friction on. The swing
decays within about 6 s and the pendulum comes to rest hanging down. Friction removes 3.031e-2 J, exactly the
potential-energy drop from the release point to hanging, $m_p g d_p (1 - \cos 175°)$.

![release near upright](results/open_loop/release_near_upright.png)

**Release horizontal** ([video](results/open_loop/release_horizontal.mp4)). The pendulum starts at 90°. Friction removes
$m_p g d_p$ = 1.519e-2 J by the time it hangs at rest.

![release horizontal](results/open_loop/release_horizontal.png)

**Torque pulse** ([video](results/open_loop/torque_pulse.mp4)). A 0.1 s pulse of 0.02 N m does 6.0e-3 J of work, mostly
spinning the arm; 1.2e-3 J of it is already lost to friction while the pulse lasts. The pendulum first swings
backwards (it lags the accelerating arm), then oscillates and decays; the arm coasts to 109° and stops. All the
motor work ends up as friction loss.

![torque pulse](results/open_loop/torque_pulse.png)

**Resonant pumping** ([video](results/open_loop/resonant_pumping.mp4)). A small torque at the 2.06 Hz small-swing
frequency builds the swing up to about ±27°, where friction removes per cycle what the motor puts in.

![resonant pumping](results/open_loop/resonant_pumping.png)

## 2026-11-02 · PID with the starting gains ($K_p = K_i = K_d = 1$)

Conditions: before the torque cap; pendulum loop only.

- **PID near upright.** The torque flips sign at every sample and grows about 2.4× per sample: 0.18, −0.39,
  0.98, −2.3, 5.7 N m, … The state stops being finite at t = 0.018 s.
- **PID from rest.** The first torque is −π N m (the error hanging down is −π); the run blows up by
  t = 0.015 s.

Both runs blow up within 20 ms; their plots end at the blow-up.

## 2026-11-07 · PID gain tuning

Conditions: `tune.py` as merged in PR #2 (starts 175°–160°, horizon 3 s, maxima 5°, 30°, 0.05 N m), then
checked under the 0.05 N m cap (PR #3). The hand-tuned first guess (0.1, 0.3, 0.0054 / −0.005, −0.005, −0.002)
catches 165°–175° but blows up from 160°, where the optimizer could not even start; hence the staged starts.

**Results.** Starting from the hand-tuned gains, every stage converges (IPOPT: Solve_Succeeded):

| | $K_p$ | $K_i$ | $K_d$ |
|---|---|---|---|
| pendulum | 0.673 | 0 (6e-10) | 0.0450 |
| arm | −0.0739 | −0.000454 | −0.0302 |

The optimizer drops the pendulum's integral: with the arm fed back, the arm loop supplies the steady torque
against arm friction. Run for 10 s from rest with the arm at 0, without the cap (as tuned):

| $\alpha_0$ | max $\lvert\alpha - 180°\rvert$ | final $\lvert\alpha - 180°\rvert$ | final $\theta$ | peak $\lvert u\rvert$ |
|---|---|---|---|---|
| 140°, 145° | blows up (0.2 s, 0.3 s) | | | |
| 150° | 30.0° | 0.000° | −0.09° | 0.353 N m |
| 160° | 20.0° | 0.000° | −0.09° | 0.235 N m |
| 170° | 10.0° | 0.000° | −0.04° | 0.118 N m |
| 175° | 5.0° | 0.000° | −0.02° | 0.059 N m |

Without the cap the gains catch from up to 30° off upright, but every start beyond 5° needs more than the
motor's 0.05 N m. **With the cap**, as the experiments run them, they catch from 160° to 175° (up to 20° off
upright), with the arm back within 0.1° and the torque at most 0.05 N m; from 155° outward the pendulum falls.
The gains are tuned and tested on the same model, so this is a best case; the real rig differs.

**Tuning with the cap in the loop.** IPOPT fails there: gains that drop the pendulum give a high but flat cost
(the dropped pendulum hardly depends on the gains), so the optimizer can settle on that plateau and report
success, and between catching and dropping the gradients reach 1e8. Without the cap, a dropped pendulum blew the
state up instead, and the resulting NaN kept the optimizer away. A derivative-free Nelder–Mead search on the
capped loop, run as a one-off check (SciPy, not part of the project), improved the capped cost over the four
starts by under 1% (4.097 to 4.062), with the P and D gains within 6% of these and the I gains still near 0,
and found no gains that catch 150° or 155°
under the cap. So the gains tuned without the cap are kept; `tune.py` stays as it is.

With the final gains and the torque cap, the PID near upright catches the pendulum, and the PID from
rest never gets it up: the pendulum never swings more than 1.6° from hanging, while the torque sits at the cap
for the whole run. A PID alone cannot swing the pendulum up; the swing-up below adds that.

## 2026-11-07 · Swing-up by energy control

Conditions: as merged in PR #3; $k$ = 50 N m/J, hand-over at 20°, back beyond 45°, whole controller capped at
0.05 N m.

**Swing-up from rest** ([video](results/swing_up/swing_up_from_rest.mp4)): one swing out to +100° builds enough
energy for the pendulum to go over to −180°, where the PID catches it at about 1 s; it stays within 2° of upright
from 1.5 s on. The arm ends one full turn round (−360°), which the wrapped arm error counts as home. The swing-up
stays within 0.05 N m and the catch needs at most about 0.035 N m, so neither the cap nor the hysteresis
changes this run. Energy balance residual 1.4e-13 J.

![swing-up from rest](results/swing_up/swing_up_from_rest.png)

**How robust it is.** Time until the pendulum stays within 2° of upright, from rest over 15 s, with the
whole controller capped at 0.05 N m ("not up": never stays up):

| $k$ [N m/J] | 5 | 10 | 20 | 50 | 100 | 200 |
|---|---|---|---|---|---|---|
| one 20° line | not up | not up | 1.4 s | 1.5 s | 1.9 s | 1.9 s |
| 20° in, 45° out | not up | not up | 1.4 s | 1.5 s | 1.5 s | 1.5 s |

Without the hysteresis, $k$ = 100 and 200 need a second attempt. At $k$ = 5 and 10 the pumping is too weak:
the swing settles with its closest approach 49° and 25° short of upright.

With $k$ = 50, on plants that differ from the one the controller assumes (it keeps the nominal pendulum for its
energy): up within 1.3–2.0 s with the pendulum or the arm 30% lighter or heavier, the pendulum 9.5 cm (the
product sheet's value [10]) or 10% longer, and friction ×0.3. With friction ×3 it never gets up (cause not
investigated).

## 2026-11-07 · Taps on the balanced pendulum

Conditions: as merged in PR #4; 20 ms torque pulses at $t$ = 5 s.

| Tap | Pendulum swings out to | Leaves the 45° window? | Back within 2° of upright | Arm swings by |
|---|---|---|---|---|
| 2.5 mN m | 1.3° | no | stays within 2° | 3.5° |
| 5 mN m | 2.6° | no | 0.15 s after the tap | 6.9° |
| 10 mN m | 5.2° | no | 0.25 s after | 13.6° |
| 20 mN m | 10.9° | no | 0.34 s after | 29.7° |
| 40 mN m | 180° (falls) | yes | 1.27 s after | 363° (a full turn) |

Up to 20 mN m the PID absorbs the tap on its own. At 40 mN m the pendulum is knocked over: it falls out of the
window, the swing-up takes back over and brings it up again a full turn round, which the wrapped errors count
as home. Halving the interval between 20 and 40 mN m, the PID alone holds up to 32.5 mN m (the pendulum swings
out to 25°) and is knocked over from 32.8 mN m.

With the swing-up behind the PID, every tap tried was recovered, up to 640 mN m, which spins the pendulum at
7,400°/s, upright again within 1.7 s in each case (15 s runs): above upright energy the swing-up's law pushes
energy out, and the PID catches it on the way.

![tap of 40 mN m](results/swing_up/swing_up_tap_40mNm.png)

## 2026-11-07 · EKF on the encoders: background research

Literature and primary sources gathered before designing the EKF. Nothing implemented yet. "Unverified" marks
what was read only from a table of contents, a snippet or a secondary source.

**Encoders.** Both QUBE-Servo 2 encoders give 2048 counts/rev in quadrature (512 lines), so the quantum is
$\Delta = 2\pi/2048 \approx 3.07\times10^{-3}$ rad (0.176°). Sources: the QUBE-Servo 2 product sheet (2017,
"Device Specifications"; manual Table 2.2 itself unverified). The Qube-Servo 3 is the same: User Manual v1.1
(2024), §2.2.2 p. 7 and Table 2.2 p. 9; `qs3_swingup.slx` converts counts with the gain 2π/512/4.

**How Quanser gets the velocities.** It uses no observer. Each angle goes through $50s/(s+50)$, a derivative
followed by a first-order low-pass at 50 rad/s (about 8 Hz):
- Balance Control lab (sp6/1a), "Constructing the Model", step 2;
- LQR lab, step 14;
- the "State X" subsystem of `qs3_lqr_ctrl.slx` and `qs3_swingup.slx`;
- the Filtering lab (sp0/2), which varies the cutoff from 10 to 200 rad/s.

The Python balance example uses 50 rad/s for θ and 100 rad/s for α at 500 Hz, discretized with Tustin
(`ddt_filter`). A third-party copy of the 2014 workbook shows $100s/(s+100)$ (unverified). None of the QUBE
labs uses a Kalman filter.

**Quantization noise** (Widrow & Kollár, *Quantization Noise*, Cambridge UP, 2008):
- *The noise model.* The quantization error can be treated as independent noise, uniform on ±Δ/2, with
  variance $\Delta^2/12$ (§4.2). This holds when the characteristic function of the quantizer's input
  vanishes beyond $2\pi/\Delta$ (Quantizing Theorem II, §4.3, eq. 4.18).
- *White noise.* The noise is white when every pair of samples meets the two-variable form of that condition
  (ch. 20; §20.3, eq. 20.43, after Sripad & Snyder 1977).
- *Where it fails.* Conditioned on the input, the error is a deterministic sawtooth (App. E, eqs. E.5–E.6),
  so for a nearly constant input (a pendulum at rest) it is not noise at all. For a slowly varying input its
  power varies with time. Inside feedback loops the conditions generally fail without dither (§17.6). A loop
  whose quantizer input spans a few quanta can show static error and limit cycles (§17.4).

**EKF formulations.**
- Simon, *Optimal State Estimation* (Wiley 2006), §13.2.2: the hybrid (continuous-discrete) EKF. Equation
  numbers unverified.
- Särkkä & Solin, *Applied Stochastic Differential Equations* (Cambridge UP 2019), §10.7, Algorithm 10.24,
  eq. 10.82: the continuous-discrete EKF.
- Särkkä & Svensson, *Bayesian Filtering and Smoothing*, 2nd ed. (2023): the discretized process noise
  $Q_d = \int_0^{\Delta t} e^{Fs} L Q_c L^T e^{F^Ts}\,ds$ (§4.2, Thm 4.3, eq. 4.11).

**Van Loan's method.** Van Loan (IEEE TAC 23(3), 1978, Thm 1) gives the exponential of a block upper-triangular
matrix. With $W = L Q_c L^T$:
$\exp\left(\begin{bmatrix} A & W \\ 0 & -A^T \end{bmatrix}\Delta t\right) = \begin{bmatrix} \Phi & \Gamma \\ 0 & \cdot \end{bmatrix}$,
and then $Q_d = \Gamma\Phi^T$ (Särkkä & Solin eqs. 6.41–6.42; Axelsson & Gustafsson 2015). This recipe was checked
numerically against quadrature, to about 1e-9. It applies Van Loan's theorem; it is not one of his own
equations.

**Consistency tests** (Bar-Shalom, Li & Kirubarajan, *Estimation with Applications to Tracking and
Navigation*, Wiley 2001, §5.4; section and equation numbers from snippets, unverified):
- single run: NEES ~ χ²(n_x) and NIS ~ χ²(n_z);
- averaged over N Monte Carlo runs: N·mean(NEES) ~ χ²(N n_x);
- single run, time-averaged NIS over K steps: K·mean(NIS) ~ χ²(K n_z), plus a whiteness test on the
  innovations.

**Published observers on Furuta pendulums.** None found that is encoder-only with its Q and R stated:
- Waibel et al., Eur. J. Control 2026 (doi:10.1016/j.ejcon.2026.101609): an EKF on hardware, but it also
  measures motor current.
- Arulmozhi & Victorie 2022 (doi:10.32604/csse.2022.023376): a linear Kalman filter and an H∞ filter,
  simulation only, with no numeric Q or R.
- Ramírez-Neria et al. 2014 (doi:10.1016/j.isatra.2013.09.023): an active-disturbance-rejection observer.

## 2026-11-07 · EKF on the encoders: first results, Q_c at its first guess

Conditions: branch feat/ekf (METHODS.md section 7).
- Encoders: Δ = 2π/2048.
- The EKF's model has viscous friction only.
- Q_c = 1e-11 (N m)² s per joint.
- R = Δ²/12.
- P0 = diag(Δ²/12, Δ²/12, 1, 1).
- 10 s runs, friction on, PID gains as in config.

| Run | RMS error θ, α | RMS error θ̇, α̇ | NEES inside 95% | NIS inside 95% | Outcome |
|---|---|---|---|---|---|
| `pid_near_upright_ekf` | 0.051°, 0.039° | 1.36, 1.03 °/s | 2% | 90% | balances, as with the true state |
| `swing_up_from_rest_ekf` | 0.051°, 0.034° | 1.28, 0.97 °/s | 2% | 90% | swings up and balances |

For reference, the RMS of a quantization error uniform over one count is Δ/√12 = 0.051°.

On `pid_near_upright_ekf`, the median NEES is 127, against about 3.4 for χ²₄. The median NIS is 1.7, against
1.4 for χ²₂. P stays symmetric to 1e-18 and positive definite.

Q_c scaled on `pid_near_upright_ekf` (normalised error = error / √P_ii, RMS over the run; 1 if P is right):

| Q_c × | normalised error θ, α, θ̇, α̇ | RMS error θ̇, α̇ [°/s] | median NEES | NEES inside | NIS inside |
|---|---|---|---|---|---|
| 1 | 6.6, 3.5, 7.4, 2.5 | 1.4, 1.0 | 127 | 2% | 90% |
| 100 | 2.8, 2.2, 1.4, 1.2 | 1.5, 2.7 | 14 | 39% | 79% |
| 10⁴ | 1.9, 1.8, 0.8, 0.9 | 4.7, 10.7 | 9.7 | 56% | 62% |

The PID balanced the pendulum in all three.

Open: Q_c is still to be tuned by hand. Raising it makes the filter more consistent but its rates worse, and
the angles stay overconfident at every Q_c tried.

## 2026-11-07 · Correlated encoder error: options from the literature

Background research for the next EKF step (exercise 4). Nothing implemented. "Unverified" marks what was read only
in an abstract, a table of contents or a secondary source.

1. **Error states (Gauss–Markov).** Each angle's error becomes a state, ε(k+1) = Ψ ε(k) + noise, with
   Ψ = exp(−DT/τ); the measurement has no white noise left (R = 0). Sources: Bryson & Henrikson, Harvard TR 533
   (1967), eqs. 2–3, the journal version 1968 (doi:10.2514/3.29327); Simon 2006 §7.2.2 (heading only).
   - At fast sampling with Ψ near 1 the update is ill-conditioned (B&H eq. 5 and footnote). That is our case:
     1 kHz, and Ψ → 1 at rest.
   - τ is fixed. A time-varying Ψ fits B&H eq. 20, but scheduling it on the estimated speed is unpublished.
   - A stationary error model keeps the unobservable θ direction bounded; a random walk would let θ̂ drift.
2. **Measurement differencing.** Use z(k+1) − Ψ z(k), in which the error cancels; no extra states (B&H eq. 6,
   eqs. 10–11; Petovello et al. 2009, unverified).
   - Ψ must be known at each step.
   - The new measurement noise is correlated with the process noise.
   - It needs the discrete Φ and Q_d explicitly.
   - At rest R is near zero again, so the ill-conditioning remains.
3. **Filters for quantized measurements.** A reading means that the angle lies inside its count, a set, not a
   noisy point. The update conditions a Gaussian prior on that cell, through the mean and variance of a
   truncated normal (erf only).
   - Source: Curry, Vander Velde & Potter, IEEE Trans. Inf. Theory 16(2), 1970 (abstract only); Curry's book,
     MIT Press 1970 (unverified).
   - It handles every speed by construction: once P fits inside the cell, a repeated reading truncates almost
     nothing, so P cannot collapse.
   - It adds no states and replaces only the update. With two angles, sequential scalar updates approximate
     the joint truncation.
   - Not applicable: Sviestins & Wigren 2000 (chains of integrators only) and Ribeiro et al. 2006 (thresholds
     at the prediction).
4. **Encoder-specific estimators.**
   - Merry et al., Mechatronics 2010: time-stamped encoder edges plus a least-squares fit. Needs hardware time
     stamps and replaces the EKF.
   - Bélanger 1992 and Brown et al. 1992: quantization models unverified.
5. **Scheduled or inflated R.**
   - Luong-Van et al., CDC 2004; Jeon, ACC 2010; Cao et al., Asian J. Control (all abstracts or snippets).
     Consistency comes only from tuning.
   - García Crespillo et al., IEEE TAES 2023, eq. 14: no fixed Gauss–Markov bound covers τ up to ∞, which
     is the case at rest.

**Decision (2026-11-07).** The quantized-measurement update (option 3). Four details are open, for the user to
think over:
1. *Two angles:* condition on the arm's count, re-fit a Gaussian, then the pendulum's (simple, a small
   approximation), or on both counts at once (a 2-D cell: bivariate truncated normal, more exact, more math).
2. *The truth's encoders:* keep them ideal (the friction model already differs from the truth), or add small
   slit-position errors the filter does not know (stricter against the inverse crime; a new modelling choice).
3. *Truncated-normal moments:* scipy.stats.truncnorm (robust in the tails), or the erf formulas by hand.
4. *The old Gaussian update:* replace it (its numbers are logged above and in PR #6), or keep both selectable.

Decided (2026-11-07): **both counts at once**, conditioning on the rectangle. Over both EKF runs the current
filter's θ–α correlation after each update has a median of +0.29, so its belief is a tilted ellipse and the
two methods would differ. This also settles detail 3: SciPy has no moments of a truncated *bivariate* normal,
so they come from the literature's formulas (to be verified) on SciPy's bivariate normal CDF.
Also decided: the simulated encoders stay ideal (the truth differs from the filter through friction), and the
quantized update replaces the old Gaussian one.

SciPy 1.18.1's `multivariate_normal.cdf` is no good here: even in 2-D it integrates by randomized quasi-Monte
Carlo (`_qmvn`, with an RNG) at a default tolerance of 1e-5. That would make the filter's update random and
inaccurate. A deterministic bivariate CDF and the truncated moments are being verified from the literature.

## 2026-11-07 · The rectangle cut: verified formulas

A background check of the math for conditioning the EKF's Gaussian belief on the 2-D count cell. References are
to arXiv or page images; mpmath at 40 digits was the reference.

- **Mean and covariance of a bivariate normal truncated to a rectangle.** Manjunath & Wilhelm, arXiv:1206.5387v1
  (2012), following Tallis 1961: eqs. 10, 11, 16–18 and 21. The journal version is J. Behav. Data Sci. 1(1),
  2021; its numbering is unverified.
  - The only bivariate quantity is the rectangle probability; everything else uses the univariate φ and Φ.
  - Test case (std 1 and 0.8, ρ 0.29, rectangle [−0.3, 0.5] × [−0.2, 0.6]): it agrees with 2-D quadrature
    and with mpmath to 3.7e-15 relative.
- **The update form** x̂ = x̂⁻ + K(m − Hx̂⁻), P = P⁻ − K(S − V)Kᵀ, with K = P⁻HᵀS⁻¹ and S = HP⁻Hᵀ.
  - A 4-D test with 3-D quadrature agrees to 2.6e-15.
  - Literature: Msechu, Roumeliotis, Ribeiro & Giannakis 2008 (IEEE TSP 56(8)), Prop. 1, eqs. 18–21, the
    scalar case; Curry et al. 1970 (abstract only).
  - Gaussian conditioning: Särkkä 2013, Lemma A.2, eqs. A.4–A.5, which needs S invertible.
- **A deterministic bivariate normal CDF from Owen's T.** Komelj 2023 (arXiv:2312.00011), eqs. 13–14, after Owen
  1980, p. 416; Owen 1956's own equation number is unverified.
  - scipy.special.owens_t: measured error ≤ 1.4e-14 relative. Patefield & Tandy 2000 claim < 75 eps.
  - Against mpmath: ≤ 5.7e-15 away from the tails.
- **Pitfalls.**
  - Inclusion–exclusion has relative error of about 1e-16/α (α is the rectangle probability).
  - Mirroring the coordinates so that all four corner CDFs are small is an exact symmetry identity, uncited.
    It cuts that error to about 1e-11 for a cell 5 std out.
  - A cell far in the tail fails *silently*: at std/width 3 with the cell 6 std out, α is off by 2% and V by
    81×, with no NaN. Failing loudly needs an explicit check on α.
  - A prior much wider than the cell (ratio ≥ 100) also loses accuracy silently. That never happens here:
    the angle priors are about 0.3 cell widths.

## 2026-11-07 · The quantized update: first results and a correction

Conditions: branch feat/quantized-update (uncommitted).
- The update conditions on the 2-D count cell: Manjunath & Wilhelm moments, Owen's-T rectangle probability.
- The code agrees with the verified values and with 2-D quadrature to about 1e-14.
- Otherwise as in the first EKF entry (P0, viscous-only model, 10 s runs).
- The surprise check is set at a cell probability of 1e-6.

**The filter diverges when Q_c is too small.** At Q_c = 1e-11 (×1), on `pid_near_upright_ekf`, at t = 0.279 s:
- the filter's arm-angle std was 2e-5 rad, while its error was 4.4e-4 rad (22 σ);
- the next count change had probability 1.4e-37 under its belief;
- the update's moments broke down, P went negative and then non-finite, and the controller lost the pendulum.

The surprise check catches this. It exposed a bug, now fixed: NEES raised on a singular P instead of
reporting. NEES is now only defined where P is a finite positive-definite covariance.

**Q_c scan** (normalised error = error / √P_ii, 1 if P is right, over the samples before any surprise; RMS
errors from `pid_near_upright_ekf`; NEES "inside" as pid / swing-up):

| Q_c × | first surprise (pid / swing-up) | NEES inside | normalised error θ, α, θ̇, α̇ (pid) | RMS error θ̇, α̇ [°/s] |
|---|---|---|---|---|
| 1 | 0.12 s / 0.14 s: pendulum lost | — | — | — |
| 100 | 1.5 s / 1.9 s: lost | — | — | — |
| 10³ | 3.2 s / 3.9 s: lost | — | — | — |
| 10⁴ | none | 80% / 84% | 1.65, 1.71, 0.83, 0.99 | 5.0, 12.2 |
| 10⁵ | none | 93% / 92% | 1.35, 1.68, 0.75, 0.96 | 10.3, 26.3 |
| 10⁶ | none | 97% / 97% | 1.15, 1.57, 0.64, 0.84 | 19.3, 50.3 |

For comparison, the old Gaussian update at ×10⁴: normalised errors 1.9, 1.8, 0.8, 0.9, RMS rate errors 4.7
and 10.7 °/s, NEES inside 56%.

**Correction.** The claim that the quantized update "cannot become overconfident at any speed" (from the
research agent's own analysis, repeated in the proposal) is wrong.
- After each cut the filter re-fits a Gaussian and forgets that its belief was already confined to the count.
  A repeated reading then cuts the tails again.
- Measured on a still pendulum with no process noise: after 1, 10, 100 and 1000 identical readings, the
  belief's std is 0.82, 0.58, 0.45 and 0.38 of the true Δ/√12.
- With the old update it falls as 1/√N: 0.10 at 100 readings and 0.03 at 1000.
- So the effect is much slower, but it is not zero. The filter's honesty still rests on Q_c.

**Decision (2026-11-07).** Research the re-fit double counting before tuning. If we then tune, the user's pick is
Q_c ×10⁴. In progress: established fixes (negative information in event-based estimation, updating only on
count changes, particle filters, beliefs that keep the confinement, set-membership, expectation propagation).

## 2026-11-07 · Re-fit double counting: options from the literature

**Root cause.** The encoder has no noise, so a reading is a fixed function of the state. In exact Bayes the
cell's indicator applies once, and repeating it changes nothing (1_cell · 1_cell = 1_cell). Double counting
comes from either re-fitting a Gaussian after each cut (ADF) or treating the rounding error as independent
noise at each sample. Gustafsson & Karlsson, Automatica 45(12), 2009, discuss the second. An independent 1-D
script reproduced our shrinkage: 0.82, 0.57, 0.44, 0.38.

1. **Event-based "negative information":** not a fix. These methods merge back into one Gaussian, so they use
   the same ADF loop, and they assume white sensor noise, for which repeated set information really is new.
   - Sijs & Lazar, IEEE TAC 57(10), 2012; Sijs et al. in Miśkowicz (ed.), CRC 2016, ch. 13.
   - Wu et al., TAC 58(4), 2013.
   - Han et al., TAC 60(10), 2015, Remark 6, name our effect: "the Gaussian assumption is no longer valid".
2. **Combined stochastic + set-membership** (Noack, Pfaff & Hanebeck, CDC 2012, eqs. 8, 10, 12). The error is a
   Gaussian part plus a bounded part. For the bounded part the double counting goes away: repeated readings
   never shrink it below (Δ/2)². Limits:
   - the method is linear only, and no EKF version was found;
   - the result is not one Gaussian, so NEES would need redefining;
   - simulations only in the paper.
3. **Pure set-membership** (Schweppe 1968; Bertsekas & Rhodes 1971). Intersecting sets is idempotent, so there is
   no double counting. It needs bounded process noise and gives no probabilities.
4. **Particle filter with the exact cell likelihood** (Karlsson & Gustafsson, EUSIPCO 2005). There is no double
   counting. Measured cost on this model: 26 ms per sample at 10³ particles and 0.28 s at 10⁴, i.e. 26–280×
   slower than real time at 1 kHz. Particle degeneracy is normally cured with jitter, which the project rules out.
5. **Richer beliefs:**
   - exact recursive density for chains of integrators only (Sviestins & Wigren 2000);
   - the SUN filter (Fasano et al. 2021): its dimension grows with every reading;
   - Gaussian sums (Sorenson & Alspach 1971): reduce the effect, at a cost that grows with the components.
6. **Expectation propagation** (Minka 2001): reduces but does not remove the effect. In the 1-D check, EP gives
   0.62, 0.50, 0.42 of Δ/√12 against ADF's 0.57, 0.44, 0.38, while exact Bayes stays at 1. It would also need a
   window re-processed every sample.
7. **Updating at count-edge times:** the KAIST group, ICCAS 2013 and IEEE TIE 63(6), 2016, abstracts only. The
   position is then exactly a cell boundary at a known time, which removes the problem at its source. It needs
   edge times: the simulated encoder would need sub-sample crossing detection, and whether the QUBE's hardware
   provides time stamps is unverified.
8. **MHE with hard cell constraints** (Rao, Rawlings & Mayne 2003): no double counting inside its window, but
   its arrival cost brings ADF back, and it needs one NLP per sample.

## 2026-11-07 · The quantized-update EKF, final: Q_c = 1e-7

Conditions: branch feat/quantized-update. Q_c = 1e-7 (N m)² s per joint (10⁴ times the first guess), set by the
user after the scan above. Otherwise as in the first EKF entry. Accepting the remaining double counting was
the user's choice ("accept and tune").

| Run | RMS error θ, α | RMS error θ̇, α̇ | NEES inside 95% | smallest cell probability | checks |
|---|---|---|---|---|---|
| `pid_near_upright_ekf` | 0.047°, 0.063° | 5.0, 12.2 °/s | 80% | 2.2e-4 | all pass |
| `swing_up_from_rest_ekf` | 0.043°, 0.061° | 4.9, 11.9 °/s | 84% | 5.8e-5 | all pass |

- The energy residual is about 3e-12 J, against 5e-14 J before; the torque now chatters, see below.
- The true-state runs are unchanged: swing-up motor work +8.7731e-02 J, as before.
- **Cost in control effort.** With the pendulum balanced (t ≥ 2 s), the RMS motor torque is 9.7e-6 N m on
  the true state and 8.3e-3 N m on the EKF. That is 850 times more, a visible chatter of about ±0.015 N m. The
  α̇ estimate's error (12 °/s RMS) goes straight through the PID's D term: 0.045 N m s/rad × 0.21 rad/s ≈
  0.01 N m.

## 2026-11-07 · System identification: the plan

The user chose friction system identification as the next increment, in small steps. The user's prior method
is maximum likelihood through a continuous-discrete EKF's innovations (DTU MPC exam, four-tank system,
`~/archive/DTU/Courses/model predictive control/reports/NLL.m`).
- **Step 1:** constant-torque runs, waiting until the arm's speed is steady and the pendulum has settled, with
  the speed read from the encoder over a long window. Then u_i = friction(ω_i). Fit viscous + Coulomb,
  b ω + τ_C sign(ω), by linear least squares. The truth's Stribeck law lies outside that model class.
- **Step 2 (later):** the user's maximum-likelihood method on dynamic data, compared with step 1.

The physics behind step 1 (walked through with the user): J dω/dt = u − friction(ω) − (pendulum torque). At
constant speed the left side is 0. Once the pendulum has settled, the arm and pendulum turn together as one
rigid body at constant speed, so the pendulum term vanishes too, and u = friction(ω).

## 2026-11-07 · Step 1 (steady-state friction curve): research

Background check, partly simulated with the repo's own model. "Unverified" marks what was not seen in the source.

- **Quanser did this test** (Lévis, Quanser blog, 12 July 2021, checked on the page). A voltage staircase from
  −2 V to +2 V in 0.1 V steps; torque k_t·I_m from the measured current, plotted against speed. The result,
  τ_brk ≈ 2.03e-4 and τ_C ≈ 1.02e-4 N m, is our config's values. The page gives no step duration or fitting
  method, and the viscous value came from the no-load current instead.
- **Constant-velocity pairs + linear least squares:** Susanto et al., IFAC 2008, §3.2, eqs. 9 and 13. The
  surveys (Armstrong-Hélouvry et al. 1994; Olsson et al. 1998) have no section numbers: full texts not reached.
- **Least squares:** Ljung 1999, §7.3 p. 203 and App. II.1–II.2. θ̂ = (ΦᵀΦ)⁻¹ΦᵀU, Cov θ̂ = λ̂(ΦᵀΦ)⁻¹, with
  λ̂ = |U − Φθ̂|²/(N − 2). The covariance assumes white errors, while here the residuals are model error:
  std(τ̂_C) = 8.3e-6 against an actual bias of 2.0e-5 N m, so the error bars understate.
- **Timing from this model:**
  - J0 = 4.07e-4 kg m², so J0/b = 0.41 s, and up to 1.6 s in the flat part of the curve near 0.1–0.3 rad/s.
  - Settling from rest: about 5 s up to 10 rad/s and 11–18 s at 20–30 rad/s, before the pendulum is still to
    one count. So wait 15–20 s, then average over 10 s or more. A staircase starts each step near steady state.
- **The cone speed:** above √(m_p g d_p/(m_p d_p² + I_yy)) = 10.7 rad/s, hanging straight down is unstable, and
  the pendulum settles on a cone with cos α = 114.1/ω² (37° at 12 rad/s). At steady state u = friction(ω) still
  holds exactly. Whether the real QUBE's pendulum cabling allows continuous rotation is unverified.
- **No sticking in the smooth law:** total friction is monotonic in ω (minimum slope 2.6e-4 N m s/rad at
  0.17 rad/s), so every torque has exactly one steady speed. The arm creeps: 5e-5 N m gives 4.1e-3 rad/s. Real
  hardware sticks below about τ_brk.
- **Speed from counts:** ω̂ = ΔN·Δ/T, error ≤ Δ/T = 3.1e-4 rad/s for T = 10 s (0.3% at 0.1 rad/s).
- **Bias of viscous + Coulomb on the Stribeck truth:**
  - Above about 0.4 rad/s the truth *is* viscous + Coulomb: the Stribeck term has died out and the tanh has
    saturated. A log grid over 0.5–30 rad/s recovers b and τ_C exactly.
  - Including 0.1 rad/s gives b̂ −0.1% and τ̂_C +19%: Coulomb absorbs the Stribeck bump.
  - So the bias is set by where the experiment puts its points (Ljung §8.3, unverified), and it hinges on
    ω_brk = 0.1 rad/s, a Simscape default rather than a measurement.
- **Relation to PEM / ML:** static least squares is the prediction-error method with the trivial predictor
  û = φᵀθ (Ljung §7.2–7.3), and it equals maximum likelihood for i.i.d. Gaussian errors (§7.4, p. 212).
  Kristensen, Madsen & Jørgensen 2004 build the likelihood from the continuous-discrete EKF's innovations (the
  user's DTU method). Step 1 is the equilibrium special case; step 2 uses the transients.
- **Note for later:** the EKF's model copies the truth's viscous value straight from config. Identified
  parameters would replace that copy with values estimated from data.

## 2026-11-07 · Step 1 (steady-state friction curve): results

Conditions: branch feat/friction-id, `uv run python sysid.py`.
- From rest with no controller: 40 torque levels (±3e-4 to ±3e-2 N m, 20 log-spaced magnitudes per direction,
  run −max → +max), each held 20 s plus 10 s of averaging, 20 simulated minutes in total (about 2 minutes of
  computing).
- Speeds from the arm's encoder counts only.
- Friction on. The truth is FRICTION_ARM (Stribeck).

All checks pass: every level was at steady state, and the energy residual is 2.0e-11 J.

| | estimate | ± LS standard error | truth | error |
|---|---|---|---|---|
| b | 9.9945e-4 N m s/rad | 4.2e-7 | 1.0000e-3 | −0.1% |
| τ_C | 1.1141e-4 N m | 4.5e-6 | 1.0200e-4 | +9.2% (2.1 standard errors) |

- The lowest level on each side (3e-4 N m → 0.097 rad/s) sits on the Stribeck peak, with residual
  ±9.1e-5 N m; the next one (0.27 rad/s) has residual ±3.2e-6. Above that the residuals form a smooth, systematic
  S-shape (about −9e-6 to +7e-6 N m), not random scatter: that is model error. The +9.2% on τ_C comes almost
  entirely from the two 0.1 rad/s points.
- The research predicted +19.8% for 20 levels log-spaced in *speed*. Levels log-spaced in *torque* put only one
  point per side below 0.25 rad/s, so here the bias is about half. The design of the experiment sets the bias.
- As predicted, the error bars understate the error.

Figure: results/sysid/friction_staircase.png.

**Residual analysis (walked through with the user, 2026-11-07).** If the model had the right shape, only random
error would be left, and the residuals would scatter around 0 with neighbours unrelated. Ours are smooth and
trace the gap between the true curve and the fitted line, so this is model error. Measurement error cannot
explain them: 3e-4 rad/s × b ≈ 3e-7 N m, about 30 times smaller than the residuals. This is also why the LS
error bars understate the error: they assume independent residuals.

Merged as PR #9. Next: step 2, maximum likelihood on dynamic data through the EKF (research in progress). Our
filter's cell probability is the one-step predictive likelihood of a quantized reading, so the candidate
objective is −Σ log cell_prob, the counterpart of the Gaussian-innovation likelihood in the user's NLL.m.

## 2026-11-07 · Step 2 (maximum likelihood through the EKF): research

Background check, partly simulated. "Unverified" marks what was not read in the source.

- **The likelihood.** −Σ log cell_prob is the textbook prediction-error decomposition (Särkkä 2013, §12.1.1,
  eq. 12.5 and Theorem 12.1, eq. 12.6) with the indicator measurement p(y|x) = 1{Hx ∈ cell}.
  - Kristensen et al. 2004's Gaussian-innovation likelihood (restated in ctsmr, arXiv:1606.00242, eqs. 6, 12,
    13; the 2004 paper not reached) is its small-cell limit, with R = S, plus a constant (own derivation).
  - Our cells are coarse: mean cell_prob ≈ 0.66, and the filter's angle std is a median 0.12 Δ. So the
    difference from the Gaussian form matters.
  - Quantized-output ML in the literature: Godoy et al. 2011 and Marelli et al. 2013 (Automatica), with
    Gaussian noise before the quantizer. Nothing found for our Gaussian-filter version with process noise.
- **Bias.** Särkkä §12.3.3, p. 193: Gaussian-filter likelihoods give biased estimates and a posterior thinner
  than the true one. Double counting adds to this: angle std 0.12 Δ against the exact ≈ 0.29 Δ.
- **Identifiability.**
  - b and τ_C separate only through the spread of |ω|; their correlation is −0.58 on the grid below.
  - τ_C's information comes mostly from |ω| < 0.4 rad/s, the Stribeck zone, so expect it to absorb the
    bump, as in step 1.
  - Keep viscous + Coulomb: adding Stribeck would remove the inverse-crime protection and couple breakaway
    torque with breakaway speed.
- **Q_c cannot be estimated jointly.** The NLL keeps falling as Q_c falls (6250 → 1840 for 1e-6 → 1e-9) until
  the filter breaks, since the truth has no noise. At 1e-9 it breaks for 6 of 9 models. Kristensen et al.,
  ADCHEM 2003, §2.4: a significant diffusion term flags a deficient drift model. So Q_c is a meter of model
  mismatch, kept fixed here.
- **Experiment.** Prefer open loop: a balancing PID keeps the arm in the Stribeck zone, and feedback correlates
  the input with the model error (Forssell & Ljung 1999; Ljung §13.4–13.5, secondhand). What matters is the
  spread of speeds and the number of reversals. Own estimates, confirmed by the grid:
  std(b) ≈ √(Q_c/∫ω² dt) and std(τ_C) ≈ √(Q_c/T), so τ_C to ±10% needs about 1000 s at Q_c = 1e-7.
- **A grid on 10 s of open-loop torque pulses** (0.5 s each with 0.5 s coasts: ±3, ±1, ±6, ±2, ±0.5 mN m),
  Q_c = 1e-7, NLL − 4085:

  | b \ τ_C | 0 | 1× | 2× |
  |---|---|---|---|
  | 0.5× | 28.90 | 23.54 | 19.48 |
  | 1× | 1.78 | 0.37 | 0.24 |
  | 1.5× | 10.95 | 13.53 | 17.38 |

  - The filter with the true Stribeck law gives 0.11.
  - A quadratic fit on a finer grid puts the minimum at (1.06 b, 1.25 τ_C), with Hessian std 10% on b and
    108% on τ_C: sharp in b, flat in τ_C.
  - 10 EKF passes take 9 s wall time on 12 cores.
- **Optimization.** The NLL is deterministic and smooth, so finite-difference quasi-Newton in log-parameters
  with a parallel gradient fits, as ctsmr does. The NLL is +∞ or NaN where the filter breaks, so the optimizer
  must stop loudly there.
- **Uncertainty.** The inverse Hessian (Särkkä eq. 12.15) or a profile likelihood; the sandwich A⁻¹BA⁻¹ for a
  wrong model class (White 1982). Here the truth is deterministic, so the real error is pure bias. A Hessian
  "std" measures only how sharp the likelihood is under the assumed Q_c. The honest check is
  cross-validation on a different experiment.

## 2026-11-07 · Step 2a (likelihood surface): results

Conditions: branch feat/likelihood-grid, `uv run python sysid.py` with SYSID_RUN = ["likelihood_grid"].
- One open-loop record from rest: 300 s of 0.5 s torque pulses plus 0.5 s coasts, amplitudes uniform in
  ±6e-3 N m, seed 1.
- Arm speed up to 4.30 rad/s, below 0.4 rad/s 19% of the time. Energy residual 9.0e-14 J.
- EKF with Q_c = 1e-7 and arm friction viscous + Coulomb on a 7×7 grid (0.5–1.5 × step 1's b, 0–2.5 × its τ_C).
- 31.5 minutes on 12 cores. No grid point broke the filter.

| b [N m s/rad] \ τ_C [N m] | 0 | 4.64e-5 | 9.28e-5 | 1.39e-4 | 1.86e-4 | 2.32e-4 | 2.79e-4 |
|---|---|---|---|---|---|---|---|
| 5.00e-4 | 1339.7 | 1238.0 | 1142.6 | 1053.5 | 971.1 | 895.5 | 827.1 |
| 6.66e-4 | 739.1 | 663.8 | 594.7 | 531.8 | 475.4 | 425.8 | 383.2 |
| 8.33e-4 | 322.7 | 272.8 | 228.8 | 191.0 | 159.7 | 135.0 | 117.2 |
| 9.99e-4 | 79.1 | 53.7 | 34.1 | 20.7 | 13.6 | 13.2 | 19.7 |
| 1.17e-3 | 1.3 | **0.0** | 4.7 | 15.5 | 32.7 | 56.5 | 87.3 |
| 1.33e-3 | 89.1 | 112.5 | 141.9 | 177.6 | 219.7 | 268.6 | 324.5 |
| 1.50e-3 | 350.1 | 399.3 | 454.6 | 516.3 | 584.7 | 660.0 | 742.5 |

(NLL − grid minimum.)
- **The minimum.** The grid minimum is at (1.17e-3, 4.6e-5). A quadratic fit to the 3×3 points around it
  puts the minimum at **b = 1.111e-3 (+11.1% against the truth's viscous) and τ_C = 9.49e-5 (−7.0% against
  its Coulomb)**.
- **The surface's own uncertainty** (inverse Hessian of the NLL): std 1.8% on b and 32% on τ_C, correlation
  −0.78. So b's +11% is about 6 of the filter's "std": a bias, as the research expected for Gaussian-filter
  likelihoods with a wrong model class.
- **The valley** runs diagonally: raising b by 1.7e-4 is offset by lowering τ_C by about 1.8e-4, i.e. a
  typical |ω| of about 1 rad/s. The Hessian's eigenvalues differ about 74× in grid units.
- **Against step 1** (b −0.1%, τ_C +9.2%, speeds up to 30 rad/s): the dynamic record reaches only 4.3 rad/s,
  where the Stribeck excess and the Coulomb step weigh more. Which of model mismatch and the filter's Gaussian
  approximation causes b's bias is open.
- A legend bug ("EKF broke" shown when nothing broke) is fixed in viz.py; the figure needs a rerun to show it.

**The valley, walked through with the user.** At the typical speed ω ≈ 1 rad/s, friction = b + τ_C. Raising b
and lowering τ_C by the same amount leaves the friction there unchanged; only the spread of speeds tells them
apart. With every speed at exactly 1 rad/s they would be unidentifiable. The data pin down the sum along the
steep direction and the split along the valley much less, hence the correlation of −0.78. Step 1's speeds
spanned 0.1–30 rad/s.

**Bias diagnostic (known-answer test, NOT a result).** To split b's +11% between model mismatch and filter
approximation, the truth's arm friction is set to viscous + Coulomb (breakaway = Coulomb), exactly the EKF's
model class. The run uses `config.LIKELIHOOD["truth_arm"]`, overridden from a scratch script so that config
keeps the real truth. Same record settings and grid.
- Smoke test, 10 s and 3×3: the minimum is still at the grid's τ_C edge (2.79e-4, 2.7× the truth), as with
  the Stribeck truth on 10 s. A first hint that the filter, not the friction model, pulls τ_C.
- **The 300 s run** (31 minutes, nothing broke; NLL − grid minimum, rows b, columns τ_C as in the main table):

  | b \ τ_C | 0 | 4.64e-5 | 9.28e-5 | 1.39e-4 | 1.86e-4 | 2.32e-4 | 2.79e-4 |
  |---|---|---|---|---|---|---|---|
  | 5.00e-4 | 1293.3 | 1194.7 | 1104.3 | 1021.5 | 946.1 | 878.1 | 817.4 |
  | 6.66e-4 | 701.8 | 630.3 | 566.7 | 510.6 | 461.7 | 420.0 | 385.3 |
  | 8.33e-4 | 297.5 | 251.6 | 213.5 | 182.6 | 158.9 | 142.2 | 132.4 |
  | 9.99e-4 | 66.2 | 45.0 | 31.3 | 24.9 | 25.4 | 33.0 | 47.4 |
  | 1.17e-3 | **0.0** | 3.2 | 13.9 | 31.8 | 56.6 | 88.5 | 127.4 |
  | 1.33e-3 | 99.6 | 127.7 | 163.2 | 206.0 | 255.8 | 312.7 | 376.6 |
  | 1.50e-3 | 371.2 | 425.0 | 486.3 | 554.8 | 630.5 | 713.3 | 803.3 |

  - The grid minimum is at (1.17e-3, 0), on the edge τ_C = 0.
  - A quadratic fit on the 3×3 points around it puts the minimum at b = 1.131e-3 (**+13.1%**) and τ_C = 3.4e-5
    (**−66%**). On the edge τ_C = 0 it gives b = 1.149e-3 (+14.9%).
  - The grid point next to the truth is 31 NLL units above the minimum.
- **Conclusion: the bias comes from the filter, not from the Stribeck mismatch.** With a truth inside the model
  class, the likelihood through this EKF (Q_c = 1e-7, Gaussian re-fit, double counting) still prefers a
  higher b and a lower τ_C, and by more than with the real truth (+11%, −7%). The Stribeck mismatch even
  moved τ_C back towards the truth. This is Särkkä §12.3.3's warning in action: a Gaussian-filter likelihood
  gives biased estimates. Why it tilts this way is not established. A hypothesis, untested: the overconfident
  angle belief at low speed penalises count changes during slow motion, which favours models with less
  low-speed friction.
- **The same diagnostic at Q_c = 1e-8** (11 minutes, fast because broken points stop early):
  - The filter broke at 36 of 49 grid points. It survives only in a narrow band along the valley, from 9.99e-4
    to 1.17e-3 in b; the breaks happen between 1.4 s and 184 s into the record.
  - The minimum is at the grid point nearest the truth: (9.99e-4, 9.28e-5), 0% and −9% against the truth's
    1e-3 and 1.02e-4, i.e. within one grid cell.
  - Its neighbours are far above: τ_C ± one step +69 and +13, b + one step +773. So the likelihood is far sharper.
- **So the filter's bias is tied to Q_c.** At 1e-7 the likelihood is biased (b +13%, τ_C −66%); at 1e-8 it is
  centred on the truth (when the truth is inside the model class). The price: the filter survives only near good
  parameters, so an optimizer started far off at low Q_c would meet NLL = ∞. Answering the user's "why not
  straight to an optimizer?": these two facts are what the grids were for, and they shape the optimizer.
  Lower Q_c in steps, each started from the last minimum (continuation).

## 2026-11-07 · EKF with step 1's identified friction: Q_c scan

Conditions: branch feat/ekf-identified-friction, scratch script (config not yet changed).
- The EKF's arm friction is viscous + Coulomb from FRICTION_ID (b 9.9945e-4, τ_C 1.1141e-4, Coulomb band
  0.01 rad/s), instead of viscous only copied from the truth.
- The two EKF twins, 10 s each.
- RMS torque is taken while balanced, t ≥ 5 s.
- "Margin" is the smallest cell probability, against the 1e-6 check.

| EKF arm model, Q_c | pid_near_upright_ekf | rate RMS err θ̇, α̇ [°/s] | RMS torque [N m] | margin | swing_up_from_rest_ekf |
|---|---|---|---|---|---|
| viscous only, 1e-7 (current) | holds | 5.0, 12.2 | 8.2e-3 | 2.2e-4 | holds |
| identified, 1e-7 | holds | 4.9, 12.3 | 8.5e-3 | — | holds |
| identified, 3e-8 | holds | 3.4, 8.1 | 5.8e-3 | 3.9e-5 | holds (margin 1.5e-4) |
| identified, 1e-8 | holds | 2.3, 5.3 | 3.8e-3 | 6.7e-6 | holds (margin 9.1e-5) |
| identified, 5e-9 | lost at 2.2 s | — | — | — | holds (rates 1.7, 4.0) |
| identified, 3e-9 and below | lost at 0.9–4.7 s | — | — | — | lost at 1.8–2.7 s |

- With the identified friction, Q_c can drop 10× (to 1e-8). That halves the velocity errors and the
  balancing torque, the chatter.
- The margin at 1e-8 is thin on the pid run: 6.7e-6, only 7× above the check. The divergence edge lies
  between 5e-9 and 1e-8.
- NEES inside is 73–84% throughout. The angles stay about 1.6–2.0× overconfident (the double counting).
- For comparison, the viscous-only EKF diverged at Q_c = 1e-8 (the earlier scan).

**Decision (2026-11-07): Q_c = 1e-8 with the identified friction**, now in config (EKF friction_arm from
FRICTION_ID). run.py, both EKF twins, all checks pass:

| Run | RMS error θ, α | RMS error θ̇, α̇ | NEES inside | smallest cell prob |
|---|---|---|---|---|
| pid_near_upright_ekf | 0.043°, 0.052° | 2.32, 5.30 °/s | 73% | 6.7e-6 |
| swing_up_from_rest_ekf | 0.038°, 0.048° | 2.20, 5.08 °/s | 79% | 9.1e-5 |

The balancing torque's RMS (t ≥ 5 s) is 3.8e-3 N m, against 8.2e-3 before: the chatter is halved. The
pendulum's friction in the EKF is still the plant's viscous value, a copy from the truth that remains.
Step 2a now has its own Q_c (LIKELIHOOD["Q_c"] = 1e-7), so its results stay reproducible; checked on 10 s, the
numbers are identical to before.

## 2026-11-08 · NMPC: design, and what a solve costs

Conditions: branch feat/nmpc (uncommitted), control.nmpc, true state, swing-up from hanging rest; timings on
this laptop (WSL, 7.8 GB, one core per process), IPOPT 3.14.19 with MUMPS, CasADi 3.8.2.

**Design (user, 2026-11-07/08).** One NMPC for swing-up and balance, no switching. Horizon 1.5 s (published
swing-up NMPCs predict about the whole swing-up; the energy swing-up catches at about 1 s, settles by 1.5 s).
Stage cost: Bryson with the PID tuner's scales (5°, 30°, 0.05 N m), periodic in both angles,
2(1+cos α)/e_p² + 2(1−cos θ)/e_a², plus the torque change per sample; velocities unweighted; no terminal cost or
constraint. First guess: a straight line to upright (it picks the swing direction). IPOPT to convergence,
exact Hessian. Literature digest: references/nmpc-literature.md.

**The grid, revised.** At first 1 ms × 1500 intervals (the estimator's rate). A 10 s run would have taken about
26 h. The user set a budget of 2 min per 10 s run. The NMPC's rate is now set by the dynamics: 20–40× the
closed-loop bandwidth (Franklin, Powell & Workman), the bandwidth ≈ 2× the upright unstable pole, 12.9 rad/s
(Stein 2003), gives 6–12 ms; 5 ms (worked on hardware, Homburger 2025; failed above 9 ms). The plant and the
EKF stay at 1 ms; the NMPC holds its torque for 5 ms. 300 intervals.

**RK4 steps per 5 ms interval in the prediction.** Worst angle error of 1.5 s predictions against a 25 µs-step
reference (itself within 2e-7° of a 12.5 µs one), 11 windows along the energy swing-up, driven by its torque:

| steps | step | worst θ error | worst α error |
|---|---|---|---|
| 1 | 5 ms | 0.078° | 0.236° (over one count, 0.176°) |
| 2 | 2.5 ms | 0.048° | 0.146° |
| 3 | 1.67 ms | 0.014° | 0.045° |
| 4 | 1.25 ms | 0.008° | 0.019° |
| 5 | 1 ms | 0.019° | 0.052° |

Not monotone (5 worse than 4): the Coulomb band of ±0.01 rad/s, where the result depends on where the steps
land. Chosen: 3 (a quarter of a count).

**Cost of a solve, version by version.**

| version | per iteration | iterations per sample | per sample | 10 s run |
|---|---|---|---|---|
| 1 ms × 1500, interpreted | 4.75 s | — (cold: 338) | — | days |
| 1 ms × 1500, compiled to C | 0.43 s | 21 | 9.5 s | ~26 h |
| 5 ms × 300, compiled | 0.045 s | 21–25 | 1.1 s | ~37 min |
| + warm start (multipliers, barrier 1e-8), cached library | 0.05–0.07 s | median 2–3; 10–65 in the first 0.2 s | mean 0.19–0.42 s | ~6–14 min |
| Gauss-Newton Hessian instead (reverted) | 0.013 s | median 7; 6 failures in the first 14 samples | mean 4.8 s | — |

- Where an iteration goes (exact Hessian): 95% function evaluations, 74% the Hessian alone; linear algebra 5%.
- Compiling: unrolling 3 RK4 steps into one expression made gcc run out of memory (> 2.7 GB); calling one RK4
  step 3 times gives the identical function (difference 0.0) and compiles in 1.8 GB, ~100 s. The library is
  cached by the hash of its C source (/tmp/furuta_nmpc), so a rerun loads it in ~1 s.
- Coulomb friction is not why the cold solve is slow: without it, 257 iterations instead of 338.
- Warm start does not change the answer, up to neighbouring local optima: solving each of 60 samples both
  ways from the same start, the torques differ at 2 samples, with costs within 0.007%, once in each
  direction.
- Gauss-Newton (the cost is a sum of squares: 2(1+cos α) = sin²α + (1+cos α)²) makes iterations 5× cheaper, but
  it drops the dynamics' curvature, and in the swing-up IPOPT then fails (Error_In_Step_Computation,
  Restoration_Failed, 3000 iterations). Even balancing it needs 7 iterations against the exact Hessian's 2.
  Reverted.
- Multi-core evaluation is not available: the pip CasADi is built without OpenMP ("Falling back to serial
  evaluation").

So with CasADi + IPOPT, the best so far is about 6–14 min per 10 s run, against the 2 min budget.

## 2026-11-08 · acados tried, then a step back: NMPC rung 1, balance from 170°

**acados (v0.6.0, built from source in ~/opt/acados; dropped from the project again).** Same problem (5 ms,
300 intervals, exact Hessian, SQP with HPIPM, mirrored Hessian blocks, merit line search). One SQP iteration
cost ~35 ms: the time is the per-stage exact Hessian of the 3-step RK4, as with IPOPT, not the solver. From the
straight-line guess the first solve ran away (residuals ~1e7, HPIPM "minimum step"); from guesses that obey the
dynamics it stalled at 1000 iterations, or converged to a poor local optimum (cost 469 against IPOPT's
164–227). Warm-started, it did not converge within 100 iterations per sample (IPOPT: 2–3). Also: WSL's own
network corrupts large TLS downloads (git and curl fail with "bad record mac"); downloads through Windows work.

**Step back (user, 2026-11-08): start small, grow.** Rung 1: balance only. nmpc_near_upright: start 170°,
arm 0, at rest; 3 s; true state; IPOPT version (compiled once and cached, warm start, exact Hessian); horizon
0.25 s (50 intervals of 5 ms), the rest as config.NMPC.

- Run time: 2 min 23 s the first time (≈100 s compiling the solver, once), 28.5 s with the cached solver,
  figure and video included.
- The pendulum is caught in about 0.1 s (torque at the 0.05 N m cap for the first ~20 ms), overshoots to
  181.3°, and stays within about 1° of upright.
- The arm swings out to +27° and comes back slowly: −12° at 2.2 s, −2° at 3 s, not settled.
- Checks pass; energy balance residual 2.6e-14 J.

**Rung 2: horizon 0.5 s, same start** (experiments now nmpc_near_upright_250ms and _500ms; same conditions).

| horizon | arm peak | arm back to 0 | arm at 3 s | pendulum overshoot | torque peaks | wall time (cached) |
|---|---|---|---|---|---|---|
| 0.25 s | +27° | 1.5 s, then swings to −12° | −2°, not settled | 181.3° | +0.05 / −0.015 N m | ~28 s |
| 0.5 s | +19° | 0.9 s, undershoot −1.4° | 0°, settled by ~1.5 s | 184.5° | +0.05 / −0.023 N m | ~25 s |

With 0.5 s the NMPC sees enough of the arm's return to bring it home; it trades a larger pendulum overshoot
for it. Both runs: checks pass, residuals 2.6e-14 and 3.4e-14 J. The wall time is mostly the figure and video;
compiling a new horizon's solver takes ~100 s once.

**Rung 3: starts further from upright, horizon 0.5 s** (nmpc_from_150deg/120deg/90deg: pendulum at rest at
α0, arm 0, 3 s, true state; no new compile: the start is a parameter of the same solver). All three caught,
no solve failed, checks pass (residuals ≤ 1.5e-12 J); 1 min 49 s for the three runs.

| start | route | torque | arm | settled |
|---|---|---|---|---|
| 150° | straight up, overshoot to 191° | cap for 0.12 s | spins a full turn (to 360°, which the periodic cost counts as home), up to 870°/s | ~1.5 s |
| 120° | down through hanging, up the other side to −180° in ~0.35 s | bang-bang, two pulses each way | within −35°..+20° | ~1.5 s |
| 90° | the same: through hanging to −180° in ~0.35 s | bang-bang | within −16°..+38° | ~1.5 s |

- From 120° and below, the NMPC does not push the pendulum up the 60–90° it is short of; it lets it fall and
  uses the swing through the bottom to come up on the other side. A 0.5 s horizon is enough for that.
- The 150° case shows the periodic arm cost at work: a whole turn of the arm costs nothing, and the NMPC uses
  it (friction loss 0.075 J against ~0.02 J in the other two).

**Rung 4: swing-up from hanging rest, horizon 0.5 s** (nmpc_from_0deg: α0 = 0, arm 0, at rest, 3 s, true
state; same solver, no compile). It works: one NMPC swings up and balances, no switching.

- Route: −0.05 N m briefly (it picks a direction), +0.05 N m for ~0.2 s, −0.05 N m for ~0.25 s, then the catch:
  upright (−180°) at ~0.55 s, overshoot to −193°, settled by ~1.5 s. The arm swings to +90° and −35°, back to 0
  by ~1.5 s.
- The energy swing-up (benchmark, same 0.05 N m cap) catches at ~1 s and settles from 1.5 s: the NMPC gets up
  in about half the time, with one swing.
- So the literature's rule (the horizon must cover the swing-up) holds, but our swing-up is short: ~0.55 s, not
  the benchmark's ~1 s on which the 1.5 s horizon was based (as Homburger: 350 ms horizon, 392 ms swing-up).
- Wall time: 31 s for the 3 s run, figure and video included. Checks pass, residual 3.7e-13 J.

**NMPC against the benchmark, 10 s** (nmpc_swing_up_from_rest, horizon 0.5 s, against swing_up_from_rest,
energy swing-up + PID; both from hanging rest, true state, friction on, capped at 0.05 N m):

| | energy swing-up + PID | NMPC |
|---|---|---|
| first within 2° of upright | 0.85 s | 0.52 s |
| within 2° for good from | 1.48 s | 0.96 s |
| largest arm excursion | 363° (a full turn) | 91° |
| arm at 10 s | −0.30° | 0.00° |
| motor work | 0.088 J | 0.076 J |
| wall time, figure and video included | 17 s | 67 s |

The NMPC is upright for good about 0.5 s sooner, with a quarter of the arm travel and 13% less motor work.
A 10 s NMPC run takes 67 s, inside the user's 2 min budget. With the true state both balance with torques
near zero (RMS 1e-6 N m and below); the EKF will change that.

**With the EKF in the loop, 10 s** (the _ekf twins: the controller sees config.EKF's estimate from the quantized
encoders; otherwise as above):

| | energy swing-up + PID | NMPC |
|---|---|---|
| within 2° for good from | 1.48 s | 0.97 s |
| largest pendulum error, t ≥ 5 s | 0.159° | 0.168° |
| arm, t ≥ 5 s | ends a full turn round (360.8°) | within 0.39° of 0 |
| torque RMS, t ≥ 5 s (chatter) | 3.9e-3 N m | 2.2e-3 N m |
| motor work | 0.088 J | 0.077 J |
| EKF: smallest cell probability (check at 1e-6) | 9.1e-5 | 2.9e-6 |
| simulation only / with figure and video | 5 s / 22 s | 112 s / 155 s |

- The swing-up is unchanged by the estimation (EKF errors 0.03–0.05° in angle, 2–4°/s in rate).
- Balancing on the noisy estimate, the NMPC chatters 43% less than the PID.
- The EKF's margin to its surprise check is thin with the NMPC (2.9e-6, against 1e-6).
- The simulation takes 112 s against 50 s or so on the true state: the estimate changes the problem a little
  every sample, so warm starts save less (not measured yet). With figure and video, 155 s: over the 2 min
  budget if that covers the whole run, inside it if it covers the simulation.

**Taps on the NMPC** (nmpc_tap_*: as the PID's swing_up_tap experiments: swing-up from rest, a 20 ms torque
pulse on the pendulum at t = 5 s; NMPC horizon 0.5 s; true state). PID figures from the 2026-11-07 table.

| Tap | Swings out to (PID / NMPC) | Back within 2° (PID / NMPC) | Arm swings by (PID / NMPC) |
|---|---|---|---|
| 2.5 mN m | 1.3° / 1.2° | stays within / stays within | 3.5° / 4.0° |
| 5 mN m | 2.6° / 2.3° | 0.15 s / 0.16 s | 6.9° / 8.0° |
| 10 mN m | 5.2° / 4.8° | 0.25 s / 0.29 s | 13.6° / 15.6° |
| 20 mN m | 10.9° / 12.1° | 0.34 s / 0.37 s | 29.7° / 32.4° |
| 40 mN m | 180°, falls / 12.3° | 1.27 s / 1.02 s | 363° / 378° (a full turn) |

- Up to 20 mN m the two are within ~15% of each other; the NMPC moves the arm a little more.
- At 40 mN m the PID is knocked over and the swing-up brings the pendulum back; the NMPC never lets it fall:
  it sweeps the arm a full turn (the periodic arm cost makes that free) and holds the pendulum within 12.3°.
- Checks pass (residuals ≤ 4.0e-13 J); no solve failed. 10 min for the five 10 s runs.

## 2026-11-08 · Overlays, and taps with the EKF

**Overlays.** run.py now saves each run's time series (results/<controller>/<name>.npz) and draws
config.COMPARE's overlays (results/compare/<name>.png) from the saved runs: pendulum distance from upright,
arm angle, rates, torque, motor work, and with the EKF its errors on the pendulum angle and rate. Energy
swing-up + PID in blue, NMPC in orange. Redrawing needs no simulation; runs made in parallel processes can be
overlaid (14 runs in 7 min on the 12 cores).

**Taps with the EKF in the loop** (the _ekf twins of the tap experiments, both controllers):
- Energy swing-up + PID: 2.5 mN m holds (swings to 1.4°), 5 mN m holds (2.8°, back within 2° after 0.16 s;
  smallest cell probability 1.3e-6, at the check's edge). From 10 mN m up, within 6 ms of the tap the EKF reads
  cells it gave probability 1e-14 or less, its update loses accuracy and returns NaN, and the state blows up
  (5.010–5.017 s).
- NMPC: 5 mN m holds (2.4°, 0.17 s, arm 8.5°). 10, 20, 40 mN m: the same EKF failure, then IPOPT stops on the
  NaN state ("Invalid_Number_Detected") at 5.010–5.015 s. 2.5 mN m: the same failure 4 s after the tap, at
  9.025 s (the NMPC + EKF pair already had the thinnest margin without taps, 2.9e-6).
- Cause: the EKF has no model of the tap; its process noise (Q_c = 1e-8 per joint) says such a push is
  essentially impossible. An estimator limit, not a controller one.
- Also: an NMPC solve failure raises and aborts the run (no figure, no .npz), while a PID failure is plotted up
  to the blow-up as run.py intends. To be decided.

**NMPC failures now plotted.** A solve that does not converge goes to controller.failures; from then on the
NMPC gives NaN, so the run blows up there and run.py reports the cause and the blow-up and plots and saves the
run up to that moment (before: the run aborted with no figure). Rerun of the ten EKF tap runs (5 min, in
parallel): same outcomes as above, now all with figures, .npz and the five _ekf overlays. Each failure shows
the chain: EKF surprised (5.005–5.012 s), the pendulum-rate estimate off by up to −85°/s, the update then
returns cell probabilities that are not even probabilities (−1.2e-25, −4.1e-165: the bivariate-normal
rectangle probability loses all accuracy that deep in the tail), NaN, the controller's NaN, the blow-up.

**EKF with a push state (Gauss-Markov, tau = 50 ms, std 20 mN m): worse.** Literature digest:
references/disturbance-estimation.md. Every _ekf run failed, with or without a tap, before the tap even came:
the PID runs at 1.89 s (EKF surprised, cell probability 1e-17; state blew up at 4.89 s), the NMPC runs at
2.89 s. Replaying the recorded true-state NMPC swing-up through the filters, open loop, none diverged; the
pendulum-rate error grew with the assumed push size: RMS 1.2°/s (four states), 1.5 / 2.7 / 5.0°/s with std
1 / 5 / 20 mN m. In closed loop (PID trace, 1.0–1.89 s): d̂ swings ±10–28 mN m without any push (the filter
explains quantization by pushes), the rate estimate is off by up to 88°/s, the PID answers with torques up to
the 50 mN m cap, the pendulum is kicked, and the loop runs away into a reading of probability 1e-17. A
stationary push of 20 mN m (more than gravity's 15 mN m on the pendulum) says the pendulum is always being
pushed hard; a tap is rare and brief, which one constant-intensity model cannot say (the digest's case for a
two-mode filter). config.EKF["disturbance"] reverted to None? Not yet: decision pending.

**Push-size sweep** (std 1, 2, 5 mN m; tau 50 ms; the _ekf swing-ups and 10/20/40 mN m taps; 10 s; 2026-11-08.
Run 6 at a time inside a systemd scope capped at 4.5 GB: 12 at a time first took WSL down; see below.)

| std | energy swing-up + PID: quiet chatter (2–5 s) | PID taps 10 / 20 / 40 mN m | NMPC (any run) |
|---|---|---|---|
| none (four states) | 3.9e-3 N m | fails / fails / fails | balances (no tap); fails at taps ≥ 10 |
| 1 mN m | 4.9e-3 N m | survives the tap, blows up at 8.7 s / fails / fails | blows up at 2.60 s, before any tap |
| 2 mN m | 6.2e-3 N m | survives the tap, blows up at 7.1 s / fails / fails | blows up at 3.73 s |
| 5 mN m | 8.9e-3 N m | ok (5.4°) / ok (11.3°) / fails | blows up at 2.07 s |
| 20 mN m | — (blows up at 4.9 s) | fails | blows up at 2.89 s |

- No single push size works for both controllers. With std 5 mN m the PID survives taps up to 20 mN m, at 2.3×
  the chatter; the NMPC with any push state fails while balancing quietly, before any tap.
- The NMPC + EKF loop was already the fragile one with four states (smallest cell probability 2.9e-6, against
  9.1e-5 for the PID): why is not yet known.

**Why WSL went down (13:19).** 12 processes in parallel, each started its NMPC by regenerating the same cached
source file; a process that read it half-written compiled its own library, so several gcc's (~2 GB each) ran
at once. Fixed: each process now writes its own source file and compiles under a lock (control._compiled).
Also measured: 12 Python processes take ~4.5 GB by themselves. Batches now run in a systemd scope with a total
memory cap (the cap killed an over-full batch at 13:24 and WSL stayed up), the solver compiled first, 6 at a time.

**NMPC + EKF fragility: trace** (nmpc_swing_up_from_rest_ekf, four-state EKF; per sample, the probability of
each encoder's cell under the filter's prediction). The worst reading after the swing-up (2.9e-6, t = 2.107 s)
is the pendulum's: near upright (0.1°), the pendulum creeps at −10 to −12°/s while the filter's rate estimate
is 9–14°/s off for ~12 ms; between count crossings (a count takes ~17 ms at that speed) the repeated readings
shrink the filter's covariance (the double counting of 2026-11-07), so the next crossing comes as a surprise and
the estimate jumps by ~20°/s. With a 1 mN m push state the same mechanism runs away within a few such
crossings (rate error −23 → +55°/s, a reading of probability 6e-26, then NaN at 2.595 s). Hypothesis, not yet
tested: the NMPC's smoother torque (chatter 2.2e-3 against the PID's 3.9e-3 N m) makes the pendulum cross
counts less often than under the PID, so the filter goes longer on repeated readings.

**Dither test** (the plain-EKF pair rerun, 10 s, from 2 s on): the pendulum's encoder reading changes 69 times
a second under the energy swing-up + PID, 28 under the NMPC; the median time on one reading is 12 ms against
26 ms, the longest 85 ms against 187 ms. Under the NMPC the filter goes 2–2.5× longer on repeated readings, so
the double counting shrinks its covariance further between crossings: the hypothesis holds. The PID's chatter
acts as a dither for the estimator. A fix belongs to the estimator (the 2026-11-07 options, e.g. updates at
count-edge times), as its own increment.

## 2026-12-23: the EKF learns the rod's length as a fifth state

**Question.** Can the EKF learn the rod's length from the two encoder angles during a swing-up, fast enough to be useful?

**Conditions.** Branch claude/fervent-mendel-626aop, commit 680b85d, `length_std = 0.3`. State s = length / L_PEND at the same
mass, sdot = 0, starting at 1. Energy swing-up + PID from hanging, controllers unchanged and seeing the four states only,
tap of 5 mN m at t = 5 s, 8 s, Q_c = 3e-9. Real rod x 0.7, 1, 1.3; repeats shift the starting alpha by 0, 1e-6, 2e-6 rad.

**Prediction.** Within 5% of the truth by 0.3 s, speed error close to that of an EKF given the true length. Wrong if still
10% off at 0.3 s, or if it drifts while balancing.

| real rod | within 5% from | s at 0.1 s | s at 0.3 s | s at 8 s |
|---|---|---|---|---|
| x 0.7 | 18 ms | 0.707 | 0.700 | 0.700 |
| x 1 | 16 ms | 0.997 | 1.001 | 0.994-0.995 |
| x 1.3 | 22 ms | 1.298 | 1.300 | 1.300 |

(3 runs each; the repeats differ in the fourth digit at most up to 1 s.)

**RMS pendulum speed error, first second [deg/s]**

| real rod | length fixed at nominal | learnt | true length typed in |
|---|---|---|---|
| x 0.7 | 26.6 | 2.8 | 2.5-2.6 |
| x 1 | 1.7 | 1.8 | 1.7 |
| x 1.3 | 16.4 | 1.7 | 1.2-1.3 |

- Speed of learning: **confirmed**, much faster than predicted.
- No drift while balancing: **refuted**. 40 s runs: x 1 ends at 0.963 and 0.966 (2 runs), x 0.85 at 0.840, x 1.3 at 1.297
  (1 run each). The filter claims a std of 0.002, 0.001, 0.001.
- Cause of the drift, x 1, 40 s, 2 runs each: white noise of variance R in place of the rounding: 0.997; the exact arm
  friction in the filter: 0.965. So mostly the rounding, which the filter takes for fresh noise at every sample.
- The energy swing-up still fails with the x 0.7 rod (0 of 3), as it does with the true state. x 1 and x 1.3: 3 of 3.

**Checks.** State off: 18 recorded runs bitwise identical to before. Filter against an independent one (hand-derived
equations, adaptive ODE solver): 2e-9 over 300 samples. Halving the RK4 step: same estimates to 1e-3 (1 run per rod).
Energy residual at most 3e-12 J. A first set of 9 runs was thrown away: the test script had not changed the plant.

**Not known.** What s does when the mass, motor gain or friction is wrong
instead.

## 2026-12-23: the NMPC predicts with the learnt rod length

**Question.** Does the NMPC balance a rod 30% longer when it predicts with the length the EKF learns?

**Conditions.** As above, with the NMPC from hanging. "Learnt": each solve uses the EKF's latest s. "Nominal": the EKF
learns s, the NMPC keeps s = 1. 3 runs each.

| real rod | NMPC's length | balanced | lean after the tap [deg] |
|---|---|---|---|
| x 1.3 | learnt | 3 of 3 | 1.9 |
| x 1.3 | nominal | 0 of 3 (a solve did not converge) | - |
| x 1 | learnt | 3 of 3 | 2.5-2.6 (today 2.5) |
| x 0.7 | learnt | 3 of 3 | 3.7-3.8 (today 2.9) |

- Predictions (learnt balances all three rods, about 2.0 deg on the longer; nominal loses the longer one): **confirmed**.
- Unexpected: the shorter rod leans more with the learnt length than with today's code. Not explained.
- s at 8 s: 1.297, 0.996-0.997, 0.696-0.697.

**Checks.** The length input gives the same torque as an NMPC built for that rod, to rounding (5 states, s = 1 and 1.3).
Option off: 18 recorded runs bitwise identical. Energy residual at most 5e-13 J.

## 2026-12-23: the learnt length held near upright, so that it no longer drifts

**Change.** Within 20 deg of upright the length's row of the Kalman gain is 0 (the Schmidt-Kalman "consider" update).
`EKF["length"] = dict(std=0.3, hold=deg(20))`; off by default.

**Conditions.** 40 s from hanging, tap of 5 mN m at t = 5 s, otherwise as above.

| controller | real rod | error of s at 40 s, before | with the hold |
|---|---|---|---|
| swing-up + PID | x 1 | -3.4 to -3.7% (2 runs) | 0.00% (3 runs) |
| swing-up + PID | x 1.3 | -0.3% (1 run) | +0.01 to +0.05% (3 runs) |
| swing-up + PID | x 0.85 | -1.2% (1 run) | 0.00 to +0.06% (3 runs) |
| NMPC | x 1 | not run | -0.10% (1 run) |
| NMPC | x 1.3 | not run | -0.06% (1 run) |
| NMPC | x 0.7 | not run | +0.06% (1 run) |

- Predictions (constant while held, below 0.5% at 40 s, balancing unchanged): **confirmed**. All 12 runs stay up.
- After a 40 mN m tap the PID drops the pendulum, as always; it swings up again and s is within 0.03% at 40 s (x 1 and
  x 1.3, 1 run each).

**Checks.** Matches the independent filter to 5e-9 through upright (53 samples held). Option off: 17 recorded runs bitwise
identical. Energy residual at most 4e-12 J.

**Not known.** What s does when the mass, motor gain or friction is wrong instead.

## 2026-12-23: the length state when something else is wrong (with the energy swing-up + PID; with the NMPC: 2026-12-31)

**Question.** With the rod's length right, does the filter blame a wrong motor gain, mass or friction on the length?

**Conditions.** Commit 05f3d87, `length=dict(std=0.3, hold=deg(20))`, energy swing-up + PID from hanging, 8 s, tap 5 mN m at
5 s. One parameter of the plant 30% off, 3 runs each. The real length factor is 1, so any deviation is an error.

| plant | s, range at the times read | s at 8 s | pendulum speed error, first second, today / now [deg/s] | balanced |
|---|---|---|---|---|
| motor x 0.7 | 0.70 to 1.39 | 1.11 | 10.6 / 18.7 | 2 of 3 (today 3 of 3) |
| motor x 1.3 | 0.69 to 1.09 | 0.80 | 7.7 / 13.9 | 3 of 3 |
| mass x 0.7 | 0.76 to 1.01 | 0.77-0.78 | 4.5 / 12.5 | 3 of 3 |
| mass x 1.3 | 1.00 to 1.17 | 1.17 | 4.0 / 10.1 | 3 of 3 |
| friction x 0.7 | 0.93 to 0.98 | 0.98 | 2.4 / 3.5 | 3 of 3 |
| friction x 1.3 | 1.00 to 1.08 | 1.03 | 2.7 / 3.9 | 3 of 3 |

(s read at 0.05, 0.1, 0.2, 0.3, 0.5, 1, 2, 4, 5, 5.5 and 8 s.) The filter claims a std of 0.001-0.002 on s at the end.

- Prediction, first 50 ms, from the smallest unexplained torque at hanging: motor x 0.7 / 1.3 gives s = 0.68 / 1.32, mass
  x 1.3 / 0.7 gives 0.95 / 1.05. **Refuted** in timing, direction and, for the mass, size; that a wrong motor moves s by
  more than 10% **confirmed**.
- So the length state helps when the length is wrong and hurts when the motor or the mass is. It stays off.

**Resumed on 2026-12-31,** in the entry of that date, on the code of that day and through the form. As it was left: NMPC
predicting with the learnt length, same six plants, 3 runs each (18 runs, about 20 min, 4 at a time):
`python rob7.py nmpc rest T <motor|mass|friction> <0.7|1.3> <0|1e-6|2e-6>`, with rob7.py and plant.py in one folder. Today's
code there: motor 3 of 3 each, mass x 1.3 0 of 3, mass x 0.7 and friction 1 of 1 each.

(`rob7.py` and `plant.py` are in `studies/rod-length-2026-12-23/`, beside this file in project-notes.)

## 2026-12-24: the NMPC's solves that do not converge (#20): what stops IPOPT, and what gets through

**Question.** Where the warm-started solve of #20 does not converge: which part of the interior-point method stops it,
what the problem looks like there, and which of the options of #20 (continuation, IPOPT's globalization, a penalty on
the continuity constraints, SQP) converges, on the stuck solve and in closed loop.

**Conditions.** Commit `f6cb4b1`, exported with `git archive` and run with the project's environment (CasADi 3.8.2,
IPOPT 3.14.19 with MUMPS, a cloud machine with 4 cores). From hanging rest, 1.5 s, `sees=EKF`, friction on. The
simulation has no random draw: a run repeats exactly, and one run is one sample. Iterations are Newton iterations of
IPOPT, limited to 300 per warm solve unless said. N = 100 intervals of 5 ms.

| case | settings off their default | first solve that fails |
|---|---|---|
| A (the case of #20) | `ekf_length=true l_pend=0.15 nmpc_control_horizon=0.1 nmpc_u_min=-0.03 nmpc_u_max=0.04 nmpc_rate=true nmpc_rate_min=-0.01 nmpc_rate_max=0.008` | 0.560 s, iteration limit (3000) |
| A2 | A without the three rate settings | 0.695 s (#20 found 0.610 s; not reproduced) |
| B | `l_pend=0.1677` (rod x 1.3, the EKF does not learn it) | 0.670 s, `Infeasible_Problem_Detected` after 72 |
| N | none (nominal rod) | none |

Notation: x₀ the state the solve is given; τ the fraction of the way from the state the previous solution predicted
(τ = 0) to the state met (τ = 1); J* the optimal cost; "shifted" the previous primal-dual solution moved on one sample,
its last state repeated (what `control.nmpc` starts from). Warm settings: μ₀ = 1e-8, the initial point moved 1e-9
inside its bounds, the previous multipliers. Cold settings: IPOPT's defaults, μ₀ = 0.1, 1e-2 inside, the previous
multipliers not used: IPOPT starts the bound multipliers at 1 and the constraint multipliers at a least-squares
estimate, or at 0 where that estimate exceeds 1000 (its option documentation, 3.14.19; this sentence said "multipliers
0" until corrected on 2026-12-24). The rows "multipliers 0" below are runs given zero multipliers explicitly.

**1. What stops IPOPT.** Its own iteration log of the stuck solve, 300 iterations:

| | A, 0.560 s | B, 0.670 s |
|---|---|---|
| step cut by the backtracking line search | 221 (mostly 13 halvings, α = 1.2e-4) | 10 |
| step cut by the fraction-to-the-boundary rule | 8 | 36 |
| restoration phase | 6 | 27 |
| trial steps of the watchdog, undone | 66 | 0 |

- A: the full step has norm 456 and lands at J = 55.3 on a trajectory that ends 98 deg from upright (J* = 53.5), but
  with a continuity residual of 154 against 0.58 at the start. The direction is right; the linearization does not hold
  over that length.
- B: the restoration phase ends at a stationary point of the constraint violation, 5.2e-3, which IPOPT reports as
  infeasibility. A solution exists (J* = 67.0, cold settings).
- Predicted for A: the fraction-to-the-boundary rule. **Refuted.**

**2. The problem at the stuck solve.**

| | A | B |
|---|---|---|
| J* at τ = 0 and at τ = 1 | 26.7, 53.5 | 8.1, 67.0 |
| surprise in the pendulum rate | 0.034 rad/s | 0.149 rad/s |
| ∂α_N/∂α̇₀ along the previous solution, torques fixed | 623 rad per rad/s | 6620 |
| largest singular value of ∂x_N/∂x₀ | 1.8e5 | 3.3e6 |
| the previous torques applied from x₀ at τ = 0.1: pendulum at the end | 78 deg from upright | 161 deg |
| largest \|∂J*/∂x₀\| on the way from τ = 0 to 1 | 11,761 | 67,235 |
| continuity residual of the shifted start: at x₀, at the repeated last state | 0.034, 0.58 | 0.149, 0.52 |

- The previous solution is a knife-edge trajectory: it reaches upright with nothing to spare (0.0 deg from upright at
  node 94 of 100 in A, 97 in B).
- A: the old and the new solution have the same 20 torques to three digits, all on a bound in the new one (2 on u_min,
  8 on the rate limit, 10 on u_max). The multiplier of the held torque's bound is 246, then 9053; the largest continuity
  multiplier 177, then 5100. Predicted: about 0.1. **Refuted.**
- J*(τ) is continuous. A: 27.12 at τ = 0.3125, 29.27 at 0.375, 53.48 at 1. B: 8.287 at 0.54297, 8.725 at 0.54492, 23.59
  at 0.54688, 50.97 at 0.5625, 66.96 at 1: the change sits within 0.03 deg/s of pendulum rate. Followed forward and
  backward on a grid of 0.017 deg/s, the two paths give the same J*; the one forward solve at 0.54492 fails.
- Predicted: an amplification of at most e^(12.9 x 0.4) = 174. **Refuted** (623 and 6620).
- A, the 60 ms before: J* = 68.3, 60.3, 46.8, 57.8, 54.5, 56.8 at 0.500 to 0.525 s, on solutions ending 42 to 127 deg
  from upright; 36.5 at 0.530 s, over the top (42 iterations); 30.9 at 0.550 s, ending 32 deg off; 28.2 at 0.555 s, over
  the top (18 iterations). The solver followed each of these changes of kind before the one it did not. Predicted
  that the costs above 45 are solutions that fall back: **confirmed**.
- B, the last 26 samples: keeping the shifted torques costs 41 to 80 at 23 of them (8.8, 26.9 and 38.0 at the others),
  against J* = 5.2 to 8.3.

**3. The stuck solve, method by method.** Iterations to convergence at the same optimum; "no": not converged.

| method | A | B |
|---|---|---|
| shifted, warm settings (as now) | no | no |
| shifted, the last state made consistent, x_N = F(x_{N-1}, u_{N-1}) | 43 | no |
| states by forward simulation of the shifted torques from x₀, old multipliers, warm settings | 19 | 93 |
| the same, multipliers 0: warm settings / μ₀ = 0.1 | 20 / 22 | 112 / 43 |
| shifted primal, cold settings | 173 | 173 |
| continuation in x₀, K equal steps, warm settings | no for K = 1, 2; 45, 60, 70, 79 for K = 3, 5, 11, 21 | no for K = 1, 2, 3, 5, 11, 21 |
| continuation, step 1/16, halved on a failure | 69 in 16 steps | about 1000 in 24 steps, and 300 in one failed step |
| SQP, exact Hessian (CasADi `sqpmethod`, 6 variants; `blocksqp`) | no | no, NaN in iteration 1 |
| ℓ1 penalty on the continuity constraints, ρ = 1e4 | a stationary point with residual 0.003 | the same, 0.0056 |
| ρ = 1e5 | 22 (slacks at the residual, warm), 56 and 43 (cold); no with slacks 0, warm | 60 and 63 (cold only) |

- The three warm-start settings one by one (μ₀ 1e-8 or 0.1; 1e-9 or 1e-2 inside the bounds; old multipliers or 0):
  with μ₀ = 1e-8 no combination converges, in A or in B. With μ₀ = 0.1, A: 42 (1e-9, 0), 203 (1e-2, old), 243 (1e-2, 0),
  no (1e-9, old); B: 152 (1e-2, 0) and no for the other three. Predicted for B "as in A": **refuted** for the row that
  was fastest in A.
- IPOPT's globalization, each option alone on the warm settings. A converges with `accept_every_trial_step` (15),
  `mu_strategy=adaptive` with `mu_oracle=probing` (45), `start_with_resto` (48), `alpha_for_y=full` (114), `recalc_y`
  (147), `line_search_method=cg-penalty` (213); not with the watchdog off, `mu_strategy=adaptive` alone, `max_soc=0`, no
  scaling, the soft restoration off, `corrector_type=affine`; `line_search_method=penalty` is refused. B: none of the 13.
- SQP in detail, limit 100: with `qrqp` it stops after 5 iterations on a too small search direction (J = 33.0, residual
  0.26), with and without the elastic mode; with `qpoases` it reaches the limit (residual 7e2); with `osqp` NaN. This
  is CasADi's textbook SQP, uncompiled; no production SQP was tried. Predicted from the acados trial of 2026-11-08 that
  it does not converge: **confirmed**, for this SQP.
- The penalty: ‖λ*‖∞ on continuity is 5100 (A) and 451 (B), so ρ = 1e4 is above it in both, and the solver still stops
  at a point that violates continuity: a stationary point of the penalty function that is not a solution.
- A third stuck solve, B at 1.070 s (pendulum 56.5 deg from upright, 19.6 rad/s): the shifted primal with cold
  settings does not converge in 10,000; a straight line to upright (the first solve's start) takes 1601; forward
  simulation of the shifted torques with cold settings 36, with warm settings 104 (J* = 60.145); forward simulation
  with u = 0 and cold settings 32, to another optimum (J* = 57.644, ending 1.3 deg from upright).
- Predicted: the simulated start converges in under 20 in A (**confirmed**, 19); 11 equal steps converge in A
  (**confirmed**).

**4. Closed loop, 1.5 s.** Each method at every sample; 3 repeats, the starting pendulum angle shifted by 0, 1e-6 and
2e-6 rad. Runs out of 3 with no failed solve, and the time of the first failure.

| method | A | A2 | B | N |
|---|---|---|---|---|
| shifted, warm settings (as now) | 0 (0.560) | 0 (0.695, 0.695, 0.595) | 0 (0.670) | 3 |
| the same, and cold settings (3000) after a failure; a reference only | 3 | 0 (0.750, 0.750, 0.595) | 0 (1.070) | 3 |
| last state made consistent | 0 (0.630) | 0 (0.650, 0.650, 0.620) | 0 (0.300) | 3 |
| forward-simulated states, old multipliers, warm settings | 3 | 3 | 0 (1.350, 1.045, 1.045) | 3 |
| continuation: step halved on a failure, doubled on a success, floor 2⁻¹², 100 per step | 3 | 3 | 0 (1.070) | 3 |

- N: 814 to 822 iterations after the first solve for every method, 1201 to 1230 with the forward-simulated states; the
  pendulum is within 2 deg from 0.964 s. Predicted no failure for N: **confirmed**.
- Where A and A2 run through, the pendulum is 5 to 6 deg from upright at 1.5 s. Iterations in A: 3201 to 3214 with
  continuation (14 extra solves), 4161 to 4275 with the forward-simulated states, 4227 to 4240 with the reference. One
  repeat of A2 with continuation takes 14,340 iterations and 200 extra solves, and ends 72 deg from upright.
- For the method used now, the three repeats are identical in A and fail at the same solve in B: the shift is too
  small to act as a new sample.
- The 7th digit of a weight decides. The same runs made by mistake on `5a443ac`, one each: its weights are 131.312
  and 3.64756 where `f6cb4b1` computes 131.31225… and 3.6475626…. There A and A2 have no failed solve with any method
  (the pendulum 104 deg from upright at 1.5 s). B fails at 0.300 s with the method used now and with the consistent
  last state, at 1.070 s with the reference and with continuation.

**Not known.** A production SQP (acados was last tried on 2026-11-08). The forward-simulated start with cold settings
in closed loop. The penalty and IPOPT's options in closed loop. Runs longer than 1.5 s. Whether a terminal cost or a
longer control horizon removes the knife-edge solutions. Why A does not swing up on `5a443ac`.

(The scripts and IPOPT's two iteration logs are in `studies/stuck-solver-2026-12-24/`, beside this file in
project-notes; the saved solves are not kept. They run from that folder with the export of `f6cb4b1` in a folder
named f6 beside it and the project's Python: `capture.py` saves a run's solves, `replay.py`, `look.py`, `stage1a.py` to `stage1d.py`, `stage2.py`
and `last.py` work on a saved solve, `runcase.py` with `pool.py` and `summary2.py` make the closed-loop table.)

## 2026-12-25: is the cause of #20 upstream? The prediction horizon, and the warm start's own code

**Question.** The developer's: does the cause of #20 lie upstream of the solver, or in the complexity of the code already there?

**Conditions.** Commit `f6cb4b1`, 1.5 s from the stable equilibrium, warm OCPs limited to 300 Newton iterations unless said.
Simulations N, A, A2, B as in the entry of 2026-12-24. A-free: A with the input free over the whole prediction horizon.
"Perfect model": the plant is the NMPC's own F, state feedback, no EKF, the right pendulum length given. Measured 2026-12-24
and 25. The angles are distances of the pendulum from the unstable equilibrium.

**1. Perfect model, prediction horizon 0.5 s, one start.** The solver converges in every OCP of N, A, A2 and B. But A and A2 do
not swing up: the arm turns 5.7 times and the pendulum stays 82 to 115 deg away. The first optimal trajectory ends 18 (N), 63
(B), 104 (A2), 107 deg (A) away. In B, J* rises from 69 to 120 between 0.3 and 0.6 s.

**2. The warm start's code.**
- **An error, from #19:** with a control horizon shorter than the prediction horizon, the shift gives the last free input's
  Lagrange multiplier to the last two inputs; it belongs to the constant tail alone. Gradient of the Lagrangian of the NLP with
  respect to the inputs at the initial guess, perfect model, median over the OCPs: 2e-4 (N), 2e-3 (B), 200 (A), 190 (A2).
- The repeated last state is the only violation of the dynamic constraints with a perfect model: up to 0.36 (N), 1.2 (A), 1.3
  (A2), 1.1 (B).
- With the EKF, 0.5 s. "Multipliers" is a rough correction (the doubled one set to 0), not the exact one:

| code | A stops at | A2 stops at | B stops at | N |
|---|---|---|---|---|
| as it is (A, A2: starts 0, 1e-4 deg) | 0.560, 0.560 s | 0.695, 0.595 s | 0.670 s | converges |
| multipliers corrected (2 starts) | 0.100, 0.100 s | not finished | not run | not run |
| the same, and the last state consistent (2 starts) | not finished | 0.620, 0.620 s | not run | not run |
| no multipliers, IPOPT's default settings, limit 1000 (1 start) | 0.660 s | 0.585 s | 1.070 s | converges, 7.7 iterations per OCP |

  None of them cures it.

**3. The prediction horizon, perfect model.** Starts 0, 1, 2 deg. Simulations that come within 2 deg, out of 3:

| | 0.5 s | 1.0 s | 1.5 s |
|---|---|---|---|
| N | 3, at 0.52 s | 3, at 0.52 s | 3, at 0.52 to 0.55 s; one then goes round once more |
| B | 3, at 1.13 to 1.16 s, after falling back | 3, at 0.57 s | 3, at 1.27 to 1.28 s |
| A-free | 1; the solver does not converge in the other 2 (0.555, 0.565 s) | 3, at 0.83 to 0.97 s | 3, at 0.77 s |
| A | 0 of 2 (one stayed in the first OCP) | 0 of 3 | 0 of 1 (it stops at 0.220 s; the other 2 did not get past the first OCP) |

- Largest rise of J* above its earlier minimum, over the first J*: B 31 to 41% at 0.5 s, 0 at 1.0 and 1.5 s.
- 1.5 s finds worse local minima in the first OCP: N, start 0 deg, J* = 226.6 against 163.6 at 1.0 s; B 224 against 183.
- Predicted: N at every horizon, B at the first attempt from 1.0 s with J* no longer rising, A at none, A-free from 1.0 s:
  **confirmed**. B's late arrival at 1.5 s was not expected.

**4. The prediction horizon, with the EKF.** Starts 0, 1, 2 deg; in B the system model keeps the wrong length.

| | 0.5 s | 1.0 s |
|---|---|---|
| N | 3 of 3 converge, within 2 deg for good from 0.96 to 0.97 s | 3 of 3, from 0.91 to 0.92 s |
| A-free | 1 of 3 converges; the others stop at 0.560 and 0.570 s | 3 of 3 converge, first within 2 deg at 0.77 to 0.83 s |
| B | 0 of 3: 0.670, 0.665, 0.665 s | 0 of 3: 0.645, 0.650, 0.655 s |

- Predicted for N and A-free: **confirmed**. Predicted that B converges at 1.0 s: **refuted**.
- At 1.5 s A-free at 1.0 s is 1.9 to 2.5 deg away and not yet settled in every simulation.
- B stops after the pendulum has come within 5 deg (0.5 s) or 7.5 deg (1.0 s) at 0.55 s and is falling again, 27 to 28 deg
  away. With the length learnt by the EKF, the same pendulum was balanced 3 of 3 at 0.5 s (2026-12-23).

**What follows.** Two causes, not one: a prediction horizon too short for the swing-up (A-free), and a wrong system model (B).
A itself does not swing up at any prediction horizon tried, so it is not a test of the solver.

**Not known.** B at 1.0 s with the learnt length. Horizons between 0.5 and 1.0 s, and their CPU time (simulations shared the
cores). Taps at 1.0 s. Whether the warm start can be simplified at 1.0 s without loss. Weights on the angular velocities.

(Scripts, results and figure: `studies/prediction-horizon-2026-12-25/`. They ran with the export of `f6cb4b1` in a folder `f6` and
copies of it changed by the `control-*.diff` files in the folders `v_now`, `v_mult`, `v_both`, `v_plain`, all five beside the folder
that the scripts ran in; `hz.sh` and `ekf.sh` make sections 3 and 4.)

## 2026-12-25: taps at a prediction horizon of 1.0 s

**Question.** Does the NMPC withstand taps at 1.0 s at least as well as at 0.5 s?

**Conditions.** `main` at `98f09b3`, NMPC with the EKF, every other setting at its default, from the stable equilibrium, 6 s, a 20 ms
tap at 3 s. Starts 0, 1, 2 deg from the stable equilibrium: 3 simulations each. Ranges are over the three.

| tap | horizon | stays up | largest deviation of the pendulum | back within 2 deg | arm swings by |
|---|---|---|---|---|---|
| 5 mN m | 0.5 s | 3 of 3 | 2.5 to 2.6 deg | 0.18 s | 9 deg |
| 5 mN m | 1.0 s | 3 of 3 | 2.7 to 2.8 deg | 0.18 s | 8 to 9 deg |
| 20 mN m | 0.5 s | 3 of 3 | 13.5 to 13.6 deg | 0.38 s | 37 to 38 deg |
| 20 mN m | 1.0 s | 3 of 3 | 14.1 to 14.3 deg | 0.34 to 0.35 s | 38 deg |
| 40 mN m | 0.5 s | 3 of 3 | 16.7 to 16.9 deg | 0.95 to 0.97 s | 379 to 380 deg, ends one turn away |
| 40 mN m | 1.0 s | 3 of 3 | 30.3 to 30.8 deg | 1.21 to 1.25 s | 218 to 226 deg, comes back |
| 60 mN m | 0.5 s | 0 of 3 | one falls and swings up again; the solver does not converge in two, at 3.025 s | | |
| 60 mN m | 1.0 s | 0 of 3 | the solver does not converge in three, at 3.025 s | | |

- Predicted: up to 40 mN m the pendulum stays up at both, and the solver converges in every OCP: **confirmed**.
- Predicted: the largest deviations differ by less than 1 deg: **confirmed** at 5 and 20 mN m, **refuted** at 40 (about 14 deg more
  at 1.0 s). No prediction was made for 60 mN m.
- RMS input between 2 and 3 s: 2.0e-3 to 2.1e-3 N m at 0.5 s, 2.1e-3 to 2.5e-3 at 1.0 s.
- Wall-clock time of the 5 mN m simulations, four at a time: 83 to 90 s at 0.5 s, 280 to 291 s at 1.0 s, about three times.

**Not known.** Why the pendulum deviates more at 40 mN m. Horizons between 0.5 and 1.0 s. Where between 40 and 60 mN m the
limit lies, and whether it differs between the horizons. Why the solver does not converge after 60 mN m.

(Scripts and results: `tap.py`, `tap.sh`, `taps.json` in `studies/prediction-horizon-2026-12-25/`.)

## 2026-12-25: weights on the angular velocities in the NMPC

**Question.** What do weights on the squared angular velocities do to the swing-up and to the balancing?

**Conditions.** The branch merged as #27, NMPC with the EKF, 10 s from the stable equilibrium, no tap, both weights equal,
every other setting at its default. Three starts each, fixed before the runs: the pendulum at 0 and ±0.2 deg.

| weight [s²/rad²] | settling time (±2 deg) | peak arm rate | peak pendulum rate | RMS torque from 5 s on |
|---|---|---|---|---|
| 0 | 0.961-0.964 s | 787-789 deg/s | 920 deg/s | 2.0-2.1 mN m |
| 0.263 (1/500 of the weight on the pendulum's angle, as Homburger et al.) | 0.951-0.952 s | 761-762 deg/s | 923 deg/s | 2.5-2.6 mN m |
| 2.63 | never swings up | - | - | - |

- Predicted for 0.263, settling within 0.1 s of today's: **confirmed**. Lower peak rates: **confirmed** for the arm,
  **refuted** for the pendulum.
- Predicted for 2.63, a late swing-up or none: **confirmed**, none.
- Unexpected: the torque is rougher while balancing at 0.263. Not explained.
- Every OCP converged in the nine runs. Weights 0: identical to `5a443ac` sample by sample.

**Not known.** The two weights set apart, taps, and values between 0.263 and 2.63.

## 2026-12-25: a 45 deg step of the arm's reference, PID against NMPC

**Question.** How long until the arm stays within ±2 deg of its reference, and how far does the pendulum lean?

**Conditions.** The branch merged as #28, 10 s from the stable equilibrium, EKF, no tap, the step at 5 s, every other setting
at its default. Three starts each, fixed before the runs: the pendulum at 0 and ±0.2 deg. "Preview": the NMPC predicts
with the reference's future values.

| | swing-up + PID | NMPC | NMPC, preview |
|---|---|---|---|
| arm within ±2 deg, after the step | 0.765-0.774 s | 1.243-1.265 s | 0.919-0.923 s |
| overshoot of the arm | 0.7-0.8 deg | 3.7-3.9 deg | 3.6-3.7 deg |
| arm the wrong way first | 5.6-5.8 deg | 5.4-5.6 deg | 1.3-1.4 deg |
| largest lean of the pendulum | 5.8-5.9 deg | 5.9-6.0 deg | 2.4 deg |
| largest torque after 4 s | 50 mN m (the cap) | 30-32 mN m | 6-7 mN m |

- Predicted about 1 s for the NMPC, from the slowest poles of its LQR law, -3.3 ± 2.8j 1/s: **refuted**, 1.25 s. Predicted
  the PID about as fast: **refuted**, it is faster.
- Predicted for the preview: moves early and settles sooner than without, **confirmed**; in 0.5-0.7 s, **refuted**.
- Unexpected: the NMPC overshoots by 4 deg. Not explained. The experiment that would tell whether the finite horizon does
  it: the same step with a terminal cost, or with a longer horizon.
- At a reference of exactly 180 deg the NMPC, at rest at 0, does not move: its cost has no slope there. At 179 deg it does.
- Reference 0: identical to the runs before the change, sample by sample (NMPC with EKF, three PID runs).

## 2026-12-25: limits on the arm's angle in the NMPC, hard against soft

**Question.** Does the NMPC keep the arm inside limits narrower than it uses today (90 deg), and what does it cost?

**Conditions.** The branch merged as #29, NMPC with EKF unless said, 3 s, every other setting at its default. The soft limits'
weights: rho1 = 1e5 1/rad, rho2 = 1/(1 deg)^2. No prediction was written before the runs, so this is exploration.

| | no limit | hard | soft |
|---|---|---|---|
| swing-up, arm within ±60 deg | arm to 90 deg, settles in 0.964 s | ends at 0.295 s | passed by 0.016 deg, settles in 0.865 s |
| balanced, tap of 20 mN m at 1 s, arm within ±20 deg | leans 13.5 deg, arm to -37 deg | ends at 1.140 s | passed by 0.070 deg; the pendulum goes a whole turn round and is back within ±2 deg in 0.80 s |

- Swing-up at ±60 deg, soft, from ±0.2 deg: passed by 0.040 deg, settles in 0.861 s.
- **Hard limits ended every swing-up tried**, within 0.3 s: ±80, 60, 45 and 30 deg with the EKF, ±80 and 60 deg on the true
  state. The OCP has no solution any more: minimised under the torque cap, the
  peak arm angle over the horizon is still above the limit, by 1e-4 to 3e-2 deg. The plan touches the limit at full torque, so a small error of the model or the
  estimate is enough. With the tap the same is what IPOPT reports; it was not checked apart.
- **The largest Lagrange multiplier** of the hard limit, divided by the sampling time, over the OCPs that converged (EKF):

  | arm within | ±80 deg | ±60 deg | ±45 deg | ±30 deg |
  |---|---|---|---|---|
  | 1/rad | 4,314 | 7,354 | 96,069 | 23,514 |

  It does not grow steadily as the limit tightens. rho1 = 1e5 is above all four, by only 4 % at ±45 deg.
- **rho1 smaller:** swing-up at ±60 deg passes the limit by 0.74 deg with 1e3, 0.016 deg with 1e4 and with 1e5 (10 s runs);
  at ±45 deg by 1.4 deg with 1e4, 0.043 deg with 1e5; at ±30 deg by 2.5 and 0.049 deg. Every soft swing-up succeeded.
- Unexpected: the swing-up settles 0.1 s sooner with the soft limit of ±60 deg than with none. Not explained.
- Limits on the pendulum, one tap of 5 mN m, 178 to 182 deg: hard ends at 1.140 s; soft passes by 0.04 deg, and the
  pendulum leans 2.0 deg instead of 2.6.
- No limits: identical to the run before the change, sample by sample.

## 2026-12-25: a terminal cost and a terminal constraint in the NMPC

**Questions.** Does the finite horizon cause the NMPC's 4 deg overshoot of the 45 deg arm step (entry above)? Can the NMPC
swing up with the terminal constraint V_f(x_N) <= c at its horizon of 0.5 s?

**Conditions.** The branch merged as #30, NMPC with EKF, no tap, every other setting at its default. The step: 10 s from the
stable equilibrium, the reference from 0 to 45 deg at 5 s, three starts (0 and ±0.2 deg). The constraint: 3 s.

**Predictions, written before.** With the terminal cost's weight beta = 1, about what the LQR alone does on the NMPC's model:
within ±2 deg after 0.74 s, overshoot 1.3-1.4 deg. Constraint on: no solution at 0.5 s from the stable equilibrium, a
solution at 0.6 s, and at 0.5 s from 170 deg. No prediction for the swing-up with beta = 1 and 10.

| | beta = 0 | beta = 1 | beta = 10 |
|---|---|---|---|
| arm within ±2 deg, after the step | 1.243-1.265 s | 0.729-0.737 s | 0.645-0.652 s |
| overshoot of the arm | 3.7-3.9 deg | 1.3-1.4 deg | 1.1 deg |
| largest lean of the pendulum | 5.9-6.0 deg | 5.8-6.0 deg | 7.7-7.8 deg |
| largest torque after the step | 30-32 mN m | 33-35 mN m | 40-43 mN m |
| swing-up settles in | 0.961-0.964 s | 0.904-0.911 s | 0.870-0.878 s |

- **Confirmed, all four.** The finite horizon without a terminal cost caused the overshoot.
- **The constraint.** From the stable equilibrium at 0.5 s the first OCP has no solution. The smallest V_f(x_N) found under the
  torque cap is 1.75 c, the same from three initial guesses (a local minimum each time, so not a proof); at 0.55 s it is 0.
  At 0.6 s it swings up and settles in 0.923 s; without the constraint, 0.920 s. From 170 deg at 0.5 s: 0.215 s, without
  0.223 s.
- **The set.** c = 0.01807 with the default weights; it reaches ±11 deg in the arm's angle and ±5.1 deg in the pendulum's.
- **The condition of the theory** (Rawlings et al., Assumption 2.14), at 19,821 random points of the set, on the NMPC's own
  model with the law u = -K s: the set is never left, V_f always falls, the torque stays under the cap. The fall is at least
  the stage cost at 69 % of the points; at worst it is 0.861 of it. So beta of about 1.16 or more meets the condition at
  every point tried. Not a proof. One run with the constraint and beta = 1.2 at 0.6 s: settles in 0.910 s.
- Not measured: a tap with beta > 0; the constraint together with limits on the angles, which c does not count.

## 2026-12-25: the NMPC with the disturbance that the EKF estimates

**Questions.** Does the NMPC keep the pendulum when the EKF estimates the disturbance (it did not on 2026-11-08, with an
earlier update of the filter)? Does predicting with the estimate make a tap cost less?

**Conditions.** The branch merged as #31, NMPC with EKF, swing-up from the stable equilibrium, a tap of 20 ms at 5 s, every
other setting at its default. The filter's disturbance: tau 50 ms, std 5 mN m where not said. Three starts (0 and
±0.2 deg), 7 or 10 s. "Used": the prediction has d_hat exp(-s/tau); "ignored": none.

**Predictions, written before.** Estimated and ignored: the pendulum is kept, with a noisier torque. Used: a smaller lean
after a tap than ignored, no number; with no tap a torque noisier than 4.1 mN m.

| | not estimated | ignored | used |
|---|---|---|---|
| RMS torque, 2-5 s, no tap yet | 1.97-2.01 mN m | 4.09-4.24 mN m | 10.75-10.96 mN m |
| RMS error of the pendulum's rate, 2-5 s | 3.7-3.8 deg/s | 10.8-11.5 deg/s | 9.3-9.4 deg/s |
| tap of 5 mN m: lean | 2.53-2.58 deg | 2.28-2.55 deg | 2.77-3.12 deg |
| back within ±2 deg | 0.177-0.183 s | 0.153-0.164 s | 0.108-0.113 s |
| tap of 20 mN m: lean | 13.5-13.6 deg | 12.5-12.6 deg | 11.4-12.4 deg |
| back within ±2 deg | 0.377-0.379 s | 0.371-0.376 s | 0.370-0.378 s |

- **Kept in every run: confirmed**, also with std 1, 2 and 20 mN m (one start each, no tap). Noisier: confirmed.
- **Smaller lean when used:** refuted at 5 mN m; at 20 mN m smaller by 0.1 to 1.2 deg. The noisier torque: confirmed.
- The estimate follows the tap (its peak 18.5-19.4 of 20 mN m) but is 1.5-1.8 mN m RMS where there is no push. Not
  separated: how much of that comes from the encoders' rounding and how much from the friction the filter does not have.
- Std 1 and 2 mN m, used, one start each: RMS torque 4.95 and 7.37 mN m; lean 12.4 and 12.2 deg after 20 mN m.
- **The solver, used:** 9 to 13 OCPs of a run take more than 50 iterations, nearly all in the swing-up, the longest 1,108 to
  1,537 of the 3,000 allowed (45-66 s), and the optimal cost jumps up there (36.7 to 101.5 at 0.250 s, start 0). Ignored:
  1 OCP, the first. Every OCP converged. The reading, not tested: the new estimate moves the OCP away from the solution it
  is warm-started from. It may bear on issue #20.
- Switched off: identical to the run before the change, sample by sample.

## 2026-12-25: the NMPC's terminal cost against taps, beta = 0 and 1

**Question.** Does the terminal cost with beta = 1, better on the 45 deg arm step (entry above), cost anything after a tap?

**Conditions.** main at `75ea963`, NMPC with EKF, swing-up from the stable equilibrium, a tap of 20 ms at 5 s, 7 s,
three starts each (0 and ±0.2 deg), every other setting at its default.

**Predictions, written before.** The lean within 0.5 deg of beta = 0 at 5 and 20 mN m; the pendulum kept at 40 mN m; the RMS
torque with no tap about the same.

| | beta = 0 | beta = 1 |
|---|---|---|
| 5 mN m: lean | 2.53-2.58 deg | 2.78-2.81 deg |
| pendulum within ±2 deg | 0.177-0.183 s | 0.181-0.182 s |
| arm within ±2 deg | 0.72-0.73 s | 0.74 s |
| 20 mN m: lean | 13.5-13.6 deg | 14.1-14.5 deg |
| pendulum within ±2 deg | 0.377-0.379 s | 0.343-0.346 s |
| arm within ±2 deg | 1.31-1.34 s | 0.89-0.90 s |
| 40 mN m: lean | 16.5-16.7 deg | 16.4-17.1 deg |
| pendulum within ±2 deg | 0.965-0.969 s | 0.904-0.937 s |
| arm within ±2 deg, after a whole turn | 1.46-1.47 s | 1.46-1.50 s |
| RMS torque, 2-5 s | 1.97-2.01 mN m | 2.26-2.32 mN m |

- The lean: confirmed at 5 mN m, **refuted** at 20 mN m (0.5 to 0.95 deg more). Kept at 40 mN m: confirmed. The same torque
  noise: **refuted**, about 15 % more. Why the lean and the noise grow is not known.
- Every OCP converged; the mean iterations are the same, 2.7-2.9.
- Decided by the developer after these runs: beta = 1 by default (#32). The new default run is `nmpc_ekf_beta1`: 10 s, settles
  in 0.911 s, 48 ms per OCP on average.

## 2026-12-26: the energies written by hand, and the NMPC's CPU time (#26)

**Question.** Where does the time of an OCP go, and how much of it is the way the model is written?

**Conditions.** Branch `compact-model` (PR #36) against main at `919cf8f`. NMPC with EKF from the stable
equilibrium, no tap, every setting at its default, unless said otherwise. This laptop (WSL, i5-1235U), one run at a time,
old and new code alternately.

**Where the time goes, old code, 1 s:** the exact Hessian 73 %, the Jacobian of the constraints 25 %, IPOPT itself
almost nothing. CasADi carried the rotation matrices unsimplified into every derivative.

| scalar operations | from the rotation matrices | energies by hand |
|---|---|---|
| equations of motion | 753 | 75 |
| exact Hessian of one RK4 step | 87,399 | 4,556 |

**Predictions, written before.** The same trajectories up to rounding, but for an encoder reading that may move by one
count; an OCP 6 to 8 times shorter on average; still not real time in every OCP.

| 10 s, two runs each | before | after |
|---|---|---|
| one OCP, mean | 49.5, 51.7 ms | 7.9, 6.6 ms |
| first OCP | 1028, 869 ms | 116, 107 ms |
| largest after the first | 188, 238 ms | 36, 29 ms |
| OCPs under 5 ms | 0 % | 9, 15 % |
| Newton iterations in all | 5462 | 5409 |
| whole run | 105, 109 s | 19, 15 s |
| compiling the solver | about 100 s, 1.8 GB (2026-11-08) | 3 s, at most 0.16 GB |

- The time: confirmed, 6.3 and 7.8 times. With the learnt length 5.8 times (88.7 to 15.2 ms, beside other runs).
- Real time: not reached, as predicted. About half of what is left is IPOPT's own work (measured on a 1 s run).
- The trajectories, true state, no encoder: the same to 4e-13 deg (PID 10 s, NMPC 4 s).
- The trajectories with the EKF: the same through the swing-up, then **not** the same up to rounding. At 1.96 s (NMPC) and
  2.03 s (PID) one encoder reading rounds to the next count, and while balancing the angles then differ by up to 0.4 deg
  (NMPC, with and without the learnt length) and 0.6 deg (PID).
- That is the loop's own spread, not the new code: with the code unchanged, a start moved by 1 to 3e-12 deg gives 0.4 to
  0.5 deg (old code, PID, three starts), 0.5 to 0.7 deg (new code, PID, three starts) and 0.4 to 0.6 deg (new code, NMPC,
  two starts). So any two runs with the EKF differ this much once balanced, and the RMS torque after 5 s with them:
  2.70 to 2.85 mN m (PID), 2.20 to 2.33 mN m (NMPC).
- `tune.py`: the same gains to six digits, but for the two integral gains (Ki_pendulum, about 1e-7 both times, and
  Ki_arm in the sixth digit). One tuning rollout compiled against interpreted: 12 times faster before, 3 times now.

**Tried, not taken.** The equations of motion by hand too: 7.1 ms at best against 7.6 ms for the energies alone (1 s runs).
CasADi's `cse`: no clear difference. With the equations of motion by hand, gcc's `-O3 -march=native`: 6.4 ms against 6.8;
with four cores as well: 6.2 ms.

**A correction to 2026-11-08**, "Multi-core evaluation is not available": that holds for CasADi's own evaluation only.
The C code it generates from a map with "openmp" carries the OpenMP pragma, and runs on several cores once compiled with
`-fopenmp`.

## 2026-12-26: acados tried again: the NMPC within its sampling time (#26)

**Question.** Can every OCP after the first take less than the sampling time of 5 ms, and what does that cost in control
performance? acados was dropped on 2026-11-08: 35 ms for one SQP iteration, and no convergence.

**Conditions.** Scratch copies of branch `compact-model` (PR #36), acados as built on 2026-11-08, NMPC with EKF from
the stable equilibrium, every setting at its default. The first OCP is IPOPT's in every version (106 to 120 ms).
SQP and the real-time iteration (RTI, one SQP iteration per sampling instant) with HPIPM, 10 condensed blocks, the
derivatives of a stage built from the sensitivities of each RK4 evaluation. Five repeats per case, the start moved by 0 to
4e-6 rad. Not the plan's "timed twice": the laptop interrupts single OCPs for up to 12 ms, so each time is the median of five
identical simulations of 7 s, one at a time, Python's garbage collector off.

**The same OCP:** at IPOPT's solutions of 599 OCPs (3 s) acados' stationarity and dynamics residuals are at most 1e-7,
complementarity 1.6e-6, and the objective functions agree to 3e-10.

(The figure of CPU time and closed-loop cost is with the scripts, in `studies/acados-2026-12-26/`, beside this file in
project-notes.)

| | one OCP, mean | largest | over 5 ms | cost, swing-up, 10 s | cost after the arm step | cost after the tap |
|---|---|---|---|---|---|---|
| IPOPT, now | 6.2 ms | 23.3 ms | 79-81 % | 163.735 (0.004) | 0.880 (0.004) | 1.242 (0.021) |
| SQP to convergence | 2.8 ms | 58.5 ms | 4-5 % | 163.735 (0.005) | 0.879 (0.009) | 1.238 (0.043) |
| RTI, exact Hessian, mirrored | 0.67 ms | 1.2 ms | 0 | 163.728 (0.007) | 0.891 (0.006) | 1.241 (0.035) |
| RTI, exact Hessian, projected | 0.66 ms | 1.3 ms | 0 | 163.730 (0.003) | 0.891 (0.010) | 1.246 (0.066) |
| RTI, Gauss-Newton | 0.45 ms | 0.8 ms | 0 | 163.755 (0.004) | 0.889 (0.010) | 1.240 (0.030) |
| advanced-step RTI, level D, one extra iteration, projected | 1.2 ms | 2.1 ms | 0 | 163.730 (0.004) | 0.893 (0.006) | 1.241 (0.042) |

Cost: the NMPC's stage cost summed over the closed loop, mean of five (largest minus smallest). Arm step: 45 deg at 5 s, cost
to 10 s. Tap: 20 mN m for 20 ms at 5 s, cost to 7 s. The arm's settling and overshoot, the lean after the tap and the RMS
torque differ by less than their spreads.

**Against the predictions, written before.**
- One SQP iteration takes 1 to 2 ms: **refuted**, 0.6 ms.
- SQP converges once upright: **confirmed**. In the swing-up it does too, with up to 92 iterations.
- RTI with the exact Hessian stays under 5 ms: **confirmed** for the median of five. A single run still shows a few of its
  1399 OCPs over 5 ms, the longest 12 ms, but no OCP is over 5 ms in more than one of the five runs.
- Its loss is largest in the swing-up: **refuted**. It is 1.3 % after the arm step. An RTI has linearized with the old
  reference when the step comes, so it answers one sampling time later; one sampling time more at the old reference costs
  0.0107 (computed), about the difference.
- Gauss-Newton is the fastest: **confirmed**. It did not fail in the swing-up, which I had thought possible.

**The pendulum 30 % longer (#20) is not solved:** every version stops, in all five repeats. IPOPT at 0.645 s, SQP at 0.650 s,
advanced-step RTI at 0.595 s, RTI mirrored at 0.950 s, projected at 1.18 s and Gauss-Newton at 1.78 s on average.

**SQP on the 599 OCPs, from IPOPT's warm start, at most 100 iterations:** all converge with the exact Hessian projected;
before 1 s 95 % mirrored, 92 % convexified, 90 % Gauss-Newton, 74 % with no regularization; after 1 s all of them. From the
straight line none converges in 100 iterations; projected gets to IPOPT's objective, 163.850, with a residual of 2e-4.

**Not known.** Any other setting of the NMPC: limits on the angles and on the input's rate, a control horizon, the learnt
length, the disturbance, the terminal constraint. Other starts and larger taps.

**Also measured today, with IPOPT's or fatrop's convergence kept** (3 s, EKF, two runs each, gcc `-O3 -march=native`):

| | one OCP, mean | under 5 ms |
|---|---|---|
| IPOPT, now, `-O2` | 7.1, 7.2 ms | 24, 22 % |
| IPOPT, the flags | 6.0, 6.3 ms | 38, 34 % |
| IPOPT, the flags, derivatives built stage by stage | 4.6 to 5.0 ms (four runs) | 72 to 78 % |
| fatrop, the flags | 4.8, 5.4 ms | 75, 54 % |

The derivatives built stage by stage equal CasADi's to 3e-15; one stage's Hessian takes 1.5 us, not 3.6. fatrop needs 4.4
iterations against 2.9, and compiles in 31 to 51 s.

(Scripts in `studies/acados-2026-12-26/`, as they were run: they expect a copy of the branch as `after/` in the scratch
folder named in `ocp.py`.)

## 2026-12-26: the real-time iteration on CasADi's HPIPM (#26)

**Question.** Does the NMPC with one Gauss-Newton SQP iteration per sampling instant (RTI), built in the project's own code, stay
under the sampling time of 5 ms and control as well as IPOPT to convergence?

**Conditions.** Branch `nmpc-rti` (PR #38). NMPC with EKF, from the stable equilibrium, every setting at its default
(terminal cost beta = 1) unless said. The first OCP is IPOPT's in both. Five repeats, the start moved by 0 to 4e-6 rad. CPU
times: five identical simulations of 7 s, one at a time, Python's garbage collector off, the median of each OCP.

**Numerics first.**
- With IPOPT chosen, states, inputs and iteration counts of a 10 s swing-up are identical before and after the change.
- With the true state, 4 s, the inputs equal those of the acados version (Gauss-Newton) to 2e-8 N m.
- 6 of 599 QPs were reported as not converged, at the right answer (against the solver qrqp: 1e-14 N m). CasADi passes
  "no limit" as 1e8; times the smallest multiplier HPIPM keeps, 1e-16, that is its tolerance on the complementarity, 1e-8, so
  the test could not be met. Passed as 1e6, all 599 converge.

| | IPOPT | RTI |
|---|---|---|
| one OCP after the first, mean (tap, arm step) | 6.8, 6.6 ms | 1.35, 1.35 ms |
| largest | 27.7, 20.8 ms | 3.6, 3.4 ms |
| OCPs over 5 ms | 92, 89 % | 0 |
| closed-loop cost, swing-up, 10 s | 163.735 (0.004) | 163.757 (0.009) |
| cost after the 45 deg arm step at 5 s | 0.864 (0.005) | 0.865 (0.011) |
| cost after the tap of 20 mN m at 5 s | 1.242 (0.021) | 1.247 (0.035) |
| cost with a tap of 40 mN m, 7 s, one simulation | 169.914 | 170.015 |
| pendulum 30 % longer (#20) | stops at 0.645 s | stops at 1.10 to 1.55 s |

Mean of five (largest minus smallest).

**Against the predictions, written before.**
- 1 to 1.5 ms on average: **confirmed** from the stable equilibrium. From 90 deg it is 2.3 ms.
- No median of an OCP after the first over 5 ms: **confirmed** from the stable equilibrium, **refuted** from 90 deg, where one is
  5.5 ms.
- Swing-up within 0.02 % of IPOPT's cost: **confirmed**, 0.013 %.
- The loss of 1.3 % after the arm step is gone: **confirmed**, 0.1 %, less than the spread.
- The longer pendulum still stops the controller: **confirmed**.

**In a single simulation** 9 to 36 of the 1399 OCPs do take over 5 ms, up to 17 ms, with no more QP iterations than their
neighbours, and never the same OCP in more than two of the five. acados had 0 to 4. The cause is not known.

**Other starts, at rest, beta = 1.** From 15, 30, 45, 60, 75, 85, 95, 150, 160 and 170 deg the costs of RTI and IPOPT differ by
less than 0.5 % (one simulation each). Two groups of starts fail:
- **From 90 deg RTI leaves the arm 119 deg from its reference,** in all five repeats; still there after 20 s. The pendulum is
  balanced. RTI's plan keeps the pendulum upright now and whirls it through a turn in the last part of the horizon; as the
  horizon moves on, the turn is never made. It is near a local optimum of the OCP: IPOPT, started from RTI's plan at 2.9 s, stays there
  too (cost 82.03; from the straight line it finds 4.61). At 0.115 s IPOPT leaves this family of plans with 113 iterations; RTI does one.
- **From 105 to 148 deg (ten starts tried) neither starts:** IPOPT's first OCP does not converge. `main` does the same,
  so it is older than this branch and than the energies by hand (issue #37).

**Without the terminal cost (beta = 0) neither failure occurs:** from 60, 75, 90, 105, 120, 135 and 150 deg both solvers balance the
pendulum, the arm is within 0.2 deg of its reference at 5 s, and their costs differ by less than 0.04 % (one simulation each).
The NMPC was first shown to catch the pendulum from 90, 120 and 150 deg on 2026-11-08, with beta = 0. The runs that chose beta = 1 (2026-12-25)
had the arm step, the taps and the swing-up, not these starts.

**Not known.** Why the terminal cost makes such plans local optima. Whether another first plan, more than one iteration, or
another form of the terminal cost avoids them. Starts with the arm or the pendulum moving.

(Scripts, and the figure of the start at 90 deg, in `studies/rti-2026-12-26/`, beside this file in project-notes.)

## 2026-12-26: one OCP for every solver (branch `one-ocp`): the same OCP as before, and its CPU time

**Question.** The NMPC's OCP is now written once (`ocp.problem`); IPOPT and the real-time iteration (RTI) both take it from there,
and so does the LQR behind the terminal cost. Are the OCP and the closed loops those of `main`, where the OCP was written once
for each solver? What does it cost in CPU time?

**Conditions.** Branch `one-ocp` before its commit, against `main` at `220b26f` (a copy made with `git archive`), on this laptop
(WSL, i5-1235U). Prediction horizon 0.5 s (100 stages) and every setting at its default unless said. "State feedback": the
controller is given the true state; "output feedback": the EKF's estimate. The prediction was the refactor's: no number changes.
Where one did, its floor was measured.

**The OCP alone.**
- One OCP from the same state (arm at 0.1 rad, pendulum 15 deg from the unstable equilibrium, both moving), old code and new, IPOPT with an
  optimality tolerance of 1e-10, 50 stages, in sixteen combinations that together switch every setting on: the first input agrees
  to 8e-15 N m and the objective function to 12 digits in all sixteen. IPOPT's Newton iterations differ by up to four either way:
  the new OCP carries the previous input of every stage as a fifth state, 101 more decision variables.
- The matrix P of the terminal cost and the level c of the terminal set, in eight variants (weights of zero, constraints on the rate
  of change of the input, uneven input constraints, a sampling time of 10 ms with 2 integration steps): P identical, c to 15
  digits. The LQR's Q, S and R were typed by hand; now they are half the second derivatives of the stage cost, taken by CasADi.
- Forty deliberate mistakes put into `ocp.py`, one at a time (32 in the OCP, 6 in the SQP step, 2 in the shift): the gate catches
  39. The one left, hard state constraints also on x_0, changes nothing: the initial state constraint overwrites them.
  Repeated on `main` at `0257c09`, after the test of RTI's refusal went with the refusal: the same 39.

**Closed loops with state feedback, 6 s, old code against new.**

| solver | case | inputs apart, at most |
|---|---|---|
| IPOPT | nine: the defaults with a disturbance of 20 mN m for 0.02 s; an arm step of 45 deg with preview; beta = 0; weights on the angular velocities; input within -30 and 45 mN m; rate of change of the input within +-10 mN m; arm within +-60 deg, soft; q_arm = 0 and r_change = 0; sampling time 10 ms | 2e-8 N m; the angles 2e-6 deg |
| IPOPT | arm within +-80 deg, hard, with an arm step of 45 deg | 1e-15 N m; both stop at the OCP at 0.285 s (IPOPT: infeasible) |
| IPOPT | terminal constraint, with beta = 1 and with beta = 0 | neither converges at the first OCP, from the stable equilibrium |
| IPOPT | arm within +-60 deg and pendulum within -20 and 190 deg, soft, rate of change within +-10 mN m | 11 mN m at one instant; the angles 0.22 deg. The pendulum never reaches the unstable equilibrium in either, and IPOPT needs 53 Newton iterations per OCP in both |
| IPOPT | control horizon 0.1 s | two different closed loops, below |
| RTI | six: those of the nine that the old RTI took, but for the input constraints | 7e-8 N m; the angles 5e-6 deg |
| RTI | input within -30 and 45 mN m | 1.5 mN m; the angles 0.07 deg: inside its spread, below |

The old RTI refused the other seven cases.

**A control horizon of 0.1 s: one OCP, two local minima.** The two closed loops differ from the first OCP on: the pendulum is
first at the unstable equilibrium at 1.37 s in the old code and at 0.59 s in the new, the arm turning through 185 and 819 deg. At that first OCP
IPOPT ends at an objective of 268.135 in the old code (61 Newton iterations) and of 219.404 in the new (142). Each of the two
optimal trajectories, put into the other code's OCP, is feasible (constraint violation 1e-8), has the same objective to 9 digits
and is a KKT point there: the old IPOPT, given the new one as its initial guess, stays (inputs moved by 5e-17 N m), and one SQP
step of the new code from the old one moves the inputs by 1e-8 N m. So it is one OCP; which of its local minima IPOPT reaches
depends on how the OCP is written, here on the fifth state. No finding before this one used a control horizon.

**RTI with the input within -30 and 45 mN m: a closed loop that magnifies rounding.**
- The SQP step is the same function in both codes: from the same six random trajectories, three of them with every input at a
  bound, the new step equals the old one bit for bit, and with qpOASES in place of HPIPM to 7e-9.
- HPIPM solves these QPs: over 2 s of closed loop the first input of each of 399 QPs is within 3e-7 N m of qpOASES's, with and
  without these input constraints, at HPIPM's default tolerances and at 1e-9.
- The two closed loops are identical while the input saturates, and 0.28 mN m apart at 0.225 s, the first sampling instant at
  which it does not. Behind the saturated input the two predictions had drifted apart: the objectives of their OCPs differ by
  7e-15 at the second OCP (the first, IPOPT's, ends within its optimality tolerance in each code), by 1e-12 at 0.05 s, 2e-9 at
  0.15 s, 4e-5 at 0.2 s and 1e-3 at 0.22 s, each relative.
- The floor: sixteen starts for each code, the arm moved by multiples of 1e-10 deg. The input at 0.225 s is 7.23 mN m (standard
  deviation 0.17) in the old code and 7.22 mN m (0.24) in the new; the two samples do not differ (Kolmogorov-Smirnov p = 0.72,
  Levene p = 0.30). The unmoved start of the new code, 6.69 mN m, is the lowest of its sixteen.
- With IPOPT in place of RTI, same case, the objectives of the OCPs stay within 3e-11 of each other over those 0.22 s. The
  magnification is RTI's, in the old code as in the new.

**Output feedback, five repeats (the start moved by 0 to 4e-6 rad): the closed-loop objective.**

| | IPOPT, old | IPOPT, new | RTI, old | RTI, new |
|---|---|---|---|---|
| swing-up, 10 s | 163.735 (0.004) | 163.734 (0.006) | 163.757 (0.009) | 163.756 (0.003) |
| with an arm step of 45 deg at 5 s, 10 s | 164.582 (0.006) | 164.584 (0.009) | 164.603 (0.010) | 164.603 (0.007) |
| with a disturbance of 20 mN m at 5 s, 7 s | 164.944 (0.022) | 164.947 (0.040) | 164.969 (0.041) | 164.965 (0.041) |

Mean of five (largest minus smallest). No controller stopped. Every difference between old and new is smaller than the spread.

**CPU time** of one OCP after the first: swing-up, 10 s, output feedback, one closed-loop simulation at a time, old code and
new in turn, five each, Python's garbage collector off.

| | IPOPT, old | IPOPT, new | RTI, old | RTI, new |
|---|---|---|---|---|
| mean of the medians of each OCP over the five | 6.45 ms | 6.92 ms | 1.32 ms | 1.42 ms |
| largest of those medians | 20.1 ms | 23.6 ms | 3.8 ms | 3.3 ms |
| mean over one simulation: median of the five (least to largest) | 7.00 (6.59 to 7.40) ms | 7.62 (6.68 to 7.95) ms | 1.49 (1.38 to 1.58) ms | 1.65 (1.47 to 1.73) ms |
| OCPs over 5 ms in one simulation | 72 to 91 % | 75 to 99 % | 1.0 to 1.4 % | 0.8 to 1.9 % |
| the first OCP, IPOPT's in all four | 99 ms | 79 ms | 97 ms | 78 ms |

- New over old, pair by pair: IPOPT +1 to +14 %, RTI +6 to +11 %; by the first row +7 and +8 %. The plan foresaw 5 to 7 %.
- IPOPT, where it goes (6 s, two pairs, per OCP): the OCP's functions 3.5 -> 3.3 ms, the exact Hessian being shorter; IPOPT's
  own work 3.0 -> 3.5 ms, on 605 decision variables and 500 constraints where it had 504 and 404; and 0.07 -> 0.29 ms around
  IPOPT's call. The recorded time is now that of the solver's whole call, with what it keeps for the next warm start; the old
  code did that after stopping its clock. So 0.2 ms of the difference is the clock, not work. The Newton iterations are as many
  (5340 to 5470 in one simulation, in both).
- RTI, where it goes (6 s, three pairs, medians): the QP's matrices 0.28 -> 0.32 ms. CasADi differentiates the constraints as
  one vector, with 8 directional derivatives where a stage alone needs 5 (measured apart: 0.25 ms against 0.17 ms). HPIPM's call
  0.76 -> 0.78 ms.
- Tried, not taken: CasADi's `separate_linear`, to differentiate the nonlinear part of the constraints alone (it stops on the
  mapped stage with an assertion); CasADi's option `jac_penalty` on the integration step (the QP's matrices 0.03 ms shorter,
  IPOPT's exact Hessian 0.4 ms longer per Newton iteration).
- What would take RTI's share away: handing the solver the OCP stage by stage, so that it differentiates one stage. Not done.

**Other QP solvers, by their name alone** (three OCPs of 50 stages, the SQP step repeated 40 times, against IPOPT): HPIPM and
qpOASES end at IPOPT's optimal trajectories in all three, qpOASES in 80 to 170 ms per step against 2 to 4 ms. qrqp, DAQP and
HiGHS do so only in the one without state constraints; OSQP runs to its iteration limit with soft constraints; ProxQP ends at its
default tolerance. Gurobi is not in our CasADi.

**The code review** of the branch made one finding, a fault of the design: HPIPM's own option sat beside the QP solver's name
in `config.py`, so the name could not be changed alone. Fixed: a QP solver's options are under its name.

**Not known.** Why IPOPT's OCPs differ by up to 0.4 % in the case with both angles soft. Why RTI's closed loop magnifies a
difference of 1e-12 rad into 0.3 mN m within 0.2 s under these input constraints, and not under the default ones.

(Scripts in `studies/one-ocp-2026-12-26/`, beside this file in project-notes.)

## 2026-12-26: the real-time iteration and the terminal constraint: a correction to the plan of `one-ocp`

**What the plan said, and what holds.** The plan said that RTI, taking its QP from the one OCP, would run with every setting of
the OCP, where `main`'s refused six; and, from a scratch copy, that the SQP step repeated on one OCP "ends at IPOPT's optimum
in all eleven" combinations of settings. The second does not hold: with the terminal constraint active, the SQP step
repeated on one OCP moves away from IPOPT's optimal trajectory. Of the branch's sixteen combinations (the entry above), the
step repeated 40 times ends at IPOPT's optimal trajectory in fifteen, and 0.44 rad away from it in the one in which the
terminal constraint is active. The terminal constraint is the only inequality constraint that is nonlinear in the decision
variables w.

**What the branch does with it, decided by the developer.** The branch at first had `ocp.sqp_step` refuse such an OCP, as
`main`'s RTI refused the terminal constraint. Asked, the developer: "Ideally, the code and work flow should be the same and
errors should be loud. If RTI fails with terminal constraint on then that's fine. I prefer it over adding a hyper specific
rule". So the refusal and its test are gone: RTI takes the terminal constraint as it takes every other constraint, and where it
fails it fails as every OCP does, with a failed check.

**Conditions.** Branch `one-ocp` before its commit. One OCP of 50 stages (a prediction horizon of 0.25 s), beta = 1, from the
angle of the arm θ_1 = 0.1 rad, the angle of the pendulum θ_2 = 165 deg, the angular velocities θ̇_1 = -0.5 rad/s and
θ̇_2 = 2.0 rad/s, the previous input 0, the reference of the arm falling from 0.5 rad by 0.01 rad per sampling time. IPOPT with
an optimality tolerance of 1e-11 and its relaxation of the bounds off.

**The quantity.** At IPOPT's point: H, the exact Hessian of the Lagrangian of the NLP; M = J' W J, the Gauss-Newton Hessian
that the QP uses; H_r and M_r, both reduced to the directions that the active constraints leave free. The contraction rate is
the spectral radius of I - M_r^-1 H_r: near the KKT point, the factor by which the distance to it changes at each repeated
step. Derived, not quoted: it is the derivative of the repeated step at the KKT point with the active constraints held. Checked
on the two variants below in which the repeated step converges: the rate it showed was 0.406 where the table has 0.41, and
0.108 where the table has 0.108.

| variant of the OCP | terminal constraint | its Lagrange multiplier | contraction rate | with the curvature of the terminal constraint times its Lagrange multiplier added to M |
|---|---|---|---|---|
| A: θ_1 within -5 and 14 deg and θ_2 within 100 and 186 deg, hard; the length factor 1.1; a disturbance of 4 mN m that fades with a time constant of 0.05 s | active | 1.43 | 1.29 | 0.39 |
| A without the terminal constraint | none | | 0.41 | |
| A without the state constraints | active | 1.63 | 1.55 | 0.71 |
| A without the length factor and the disturbance | there, not active | 0 | 0.108 | 0.108 |

- A rate above 1: the repeated step moves away from the KKT point. It is above 1 in the two variants in which the terminal
  constraint is active, and below 1 without the constraint or with it not active.
- The Gauss-Newton Hessian holds the curvature of the objective function's squares and nothing of the constraints. The terminal
  constraint is s' V s <= c with s a nonlinear function of the terminal state; in H its curvature is multiplied by its Lagrange
  multiplier, 1.4 to 1.6 here.
- With that term added to M the rate is below 1 in both variants. Its convex part alone, 2 J_s' V J_s with J_s the Jacobian of
  s, gives the same two rates to three digits.

**From the literature, its abstract only.** R. Verschueren, N. van Duijkeren, R. Quirynen, M. Diehl, "Exploiting convexity in
direct optimal control: a sequential convex quadratic programming method", IEEE Conference on Decision and Control, 2016,
pp. 1099-1104: by its abstract the method uses convexities of the NLP beyond the objective function's to generalize the
Gauss-Newton Hessian and improve its local convergence. That its Hessian is the one of the table's last column is my reading; I
have not read the paper.

**Closed loops with the terminal constraint, RTI against IPOPT,** made after the refusal went: output feedback, 3 s, one
closed-loop simulation each, so no floor. J is the closed-loop objective of the entry below.

| case | J with IPOPT | J with RTI | RTI against IPOPT | angles apart, at most | stops |
|---|---|---|---|---|---|
| from θ_2 = 170 deg, beta = 0 | 0.4088 | 0.4075 | -0.34 % | 0.4 deg | none |
| from the stable equilibrium, prediction horizon 0.6 s, beta = 0 | 163.708 | 164.092 | +0.23 % | 3.4 deg | none |
| from θ_2 = 170 deg, beta = 1 | 0.4070 | 0.4066 | -0.10 % | 0.4 deg | none |
| from the stable equilibrium, prediction horizon 0.6 s, beta = 1 | 163.708 | 166.368 | +1.6 % | 15.6 deg | none |
| from θ_2 = 170 deg, beta = 1, a disturbance of 20 mN m for 0.02 s at 1.5 s | 1.6236 | 1.6304 | +0.42 % | 1.1 deg | none |

- No controller stops in the five. With a prediction horizon of 0.5 s the first OCP of a swing-up, IPOPT's with either solver,
  does not converge with the terminal constraint, in `main` as in the branch (the entry above).
- For scale, with a prediction horizon of 0.5 s and no terminal constraint: over five repeats J of the swing-up spread by
  0.004 %, and by 0.02 % with a disturbance (the entry on the one OCP, above); over three repeats of case 24 of the entry
  below, which starts at the unstable equilibrium, by 2 %. So the two swing-ups here differ by more than repeats did there,
  and the three others may not.
- The first two pairs are in the Lab as `one-ocp-ipopt-terminal-set-170`, `one-ocp-rti-terminal-set-170`,
  `one-ocp-ipopt-terminal-set-h0.6` and `one-ocp-rti-terminal-set-h0.6`.

**Not known.** Whether the terminal constraint is active in these closed loops, and for how long: its Lagrange multiplier was
not read. Whether a closed loop exists in which RTI fails with it.

(Scripts: `rate.py`, in `studies/one-ocp-2026-12-26/the-ocp-alone/`, and `terminal.py`, in
`studies/one-ocp-2026-12-26/stress-test/`, beside this file in project-notes.)

## 2026-12-26: the real-time iteration against IPOPT: moving references, constraints, plant-model mismatch, random initial states (branch `one-ocp`)

**Question.** One number for each case: the closed-loop objective J with RTI against the one with IPOPT. Beside it: whether a
controller stops, and whether RTI's CPU time stays inside the sampling time of 5 ms when constraints are active.

**Conditions.** Branch `one-ocp` before its commit, on this laptop (WSL, i5-1235U). Output feedback (the EKF's estimate), a
prediction horizon of 0.5 s, every setting at its default unless the case says so; from the stable equilibrium, 10 s.
- *The task of cases 13 to 25 and 27 to 33:* the reference of the arm steps to 45 deg at 4 s, and a disturbance of 20 mN m
  lasting 0.02 s acts on the pendulum at 7 s.
- *A moving reference* (cases 1 to 12 and 26) starts at 2 s. "Preview": the OCP is given the reference over its prediction
  horizon; without it, the present value of the reference, held. The form has only a step, so a script outside the project
  gives these references (issue #42 would give them a home).
- *Case 26* has at once: a sine of 45 deg at 0.25 Hz with preview, the input within ±40 mN m, its rate of change within
  ±10 mN m per sampling time, θ_1 within ±80 deg and θ_2 within ±190 deg, both soft, and the disturbance at 7 s.
- *Random initial states:* twelve, with θ_1 within ±90 deg, θ_2 within ±180 deg, θ̇_1 within ±180 deg/s and θ̇_2 within
  ±360 deg/s; 6 s; with the terminal weight beta = 1 and beta = 0; one closed-loop simulation each.
- *Repeats:* three for each case and solver, θ_2 at the start moved by 0, 1e-6 and 2e-6 rad. In all 246 closed-loop
  simulations, six at a time inside one memory cap; their CPU times are not used.
- *J:* the sum over the sampling instants of the stage cost at the true state, times the sampling time:
  q_pendulum 2 (1 + cos θ_2) + q_arm 2 (1 - cos(θ_1 - reference)) + r u^2 + r_change (u - previous u)^2. Given as the mean
  over the repeats that go through, with the largest minus the smallest in brackets.
- *The floor* of a case: the larger of the two solvers' spreads of J over the repeats, relative to J with IPOPT.
- *"θ_2 near the unstable equilibrium from":* the first time from which the angle of the pendulum θ_2 stays within 10 deg of
  the unstable equilibrium for 0.5 s; the median of the repeats.
- *A controller stops* when its solver does not converge at an OCP, or when the trajectory it gives is not finite. The
  closed-loop simulation ends there, is saved, and is counted.

**Predictions, from the plan, said before the simulations.**
- Moving references: J within 1 % of IPOPT's, no stops; the square wave of ±80 deg without preview the likeliest exception.
- Input constraints and constraints on the rate of change of the input: within 1 % wherever IPOPT swings up. No prediction for
  ±20 mN m.
- Hard state constraints: both stop in some cases after the disturbance, when no solution exists. Soft: neither stops, and the
  bound is passed by the same amount to 0.5 deg.
- CPU time: more active constraints, more QP iterations: up to 3 ms on average, no median over 5 ms.
- Plant-model mismatch, larger disturbances, random initial states: no prediction.

**The results.**

| # | case | J with IPOPT | J with RTI | RTI against IPOPT | floor | θ_2 near the unstable equilibrium from: IPOPT, RTI | IPOPT: stops | RTI: stops | QP iterations: mean, largest |
|---|---|---|---|---|---|---|---|---|---|
| 1 | reference of the arm: sine 45 deg, 0.25 Hz | 167.053 (0.005) | 167.072 (0.004) | +0.011 % | 0.003 % | 0.49 s, 0.49 s | none | none | 4.7, 17 |
| 2 | reference of the arm: sine 45 deg, 0.25 Hz, preview | 163.907 (0.004) | 163.926 (0.002) | +0.012 % | 0.002 % | 0.49 s, 0.49 s | none | none | 4.7, 17 |
| 3 | reference of the arm: sine 45 deg, 1 Hz | 185.976 (0.022) | 185.984 (0.002) | +0.004 % | 0.012 % | 0.49 s, 0.49 s | none | none | 5.0, 17 |
| 4 | reference of the arm: sine 45 deg, 1 Hz, preview | 170.391 (0.003) | 170.412 (0.000) | +0.012 % | 0.002 % | 0.49 s, 0.49 s | none | none | 5.1, 17 |
| 5 | reference of the arm: square ±45 deg, 1 s | 186.064 (0.036) | 186.108 (0.008) | +0.024 % | 0.019 % | 0.49 s, 0.49 s | none | none | 5.1, 17 |
| 6 | reference of the arm: square ±45 deg, 1 s, preview | 169.599 (0.011) | 169.620 (0.001) | +0.012 % | 0.006 % | 0.49 s, 0.49 s | none | none | 5.0, 17 |
| 7 | reference of the arm: square ±80 deg, 1 s | 213.174 (0.021) | 213.500 (0.006) | +0.153 % | 0.010 % | 0.49 s, 0.49 s | none | none | 5.5, 17 |
| 8 | reference of the arm: square ±80 deg, 1 s, preview | 181.143 (0.006) | 181.155 (0.007) | +0.007 % | 0.004 % | 0.49 s, 0.49 s | none | none | 5.4, 17 |
| 9 | reference of the arm: ramp 180 deg/s | 200.309 (0.012) | 200.354 (0.018) | +0.022 % | 0.009 % | 0.49 s, 0.49 s | none | none | 5.2, 17 |
| 10 | reference of the arm: ramp 180 deg/s, preview | 163.981 (0.003) | 164.003 (0.001) | +0.013 % | 0.002 % | 0.49 s, 0.49 s | none | none | 5.3, 17 |
| 11 | reference of the arm: random steps, 0.5 s | 187.404 (0.038) | 187.491 (0.055) | +0.046 % | 0.029 % | 0.49 s, 0.49 s | none | none | 5.1, 17 |
| 12 | reference of the arm: random steps, 0.5 s, preview | 171.431 (0.007) | 171.457 (0.006) | +0.015 % | 0.004 % | 0.49 s, 0.49 s | none | none | 5.2, 17 |
| 13 | input within -40 and 40 mN m | 205.002 (0.052) | 205.026 (0.072) | +0.012 % | 0.035 % | 0.59 s, 0.59 s | none | none | 4.9, 16 |
| 14 | input within -30 and 30 mN m | 484.252 (0.080) | 528.554 (0.096) | +9.148 % | 0.020 % | 1.56 s, 1.43 s | none | none | 5.8, 16 |
| 15 | input within -20 and 20 mN m | 3578.093 (0.000) | 678.245 (0.904) | -81.045 % | 0.025 % | never, 1.65 s | none | 1 of 3 stop at 7.075 s | 6.4, 17 |
| 16 | input within -20 and 50 mN m | 393.836 (0.489) | 369.121 (0.234) | -6.304 % | 0.067 % | 0.94 s, 0.82 s | none | 1 of 3 stop at 7.055 s | 7.9, 53 |
| 17 | rate of change of the input within ±10 mN m per sampling time | 174.542 (0.020) | 174.552 (0.055) | +0.006 % | 0.031 % | 0.51 s, 0.51 s | none | none | 5.6, 18 |
| 18 | rate of change of the input within ±5 mN m per sampling time | 190.547 (0.099) | 190.518 (0.103) | -0.015 % | 0.054 % | 0.55 s, 0.55 s | none | none | 6.3, 16 |
| 19 | rate of change of the input within ±2 mN m per sampling time | 487.521 (12.390) | 401.697 (90.153) | -17.604 % | 18.492 % | 1.32 s, 1.24 s | 1 of 3 stop at 7.155 s | 1 of 3 stop at 7.180 s | 8.3, 26 |
| 20 | angle of the arm θ_1 within ±80 deg, hard | none | none |  |  | stops before, stops before | 3 of 3 stop at 0.300 s | 3 of 3 stop at 0.300 s | 15.0, 100 |
| 21 | angle of the arm θ_1 within ±80 deg, soft | 166.512 (0.012) | 166.519 (0.026) | +0.004 % | 0.015 % | 0.48 s, 0.48 s | none | none | 5.2, 17 |
| 22 | angle of the arm θ_1 within ±60 deg, hard | none | none |  |  | stops before, stops before | 3 of 3 stop at 0.300 s | 3 of 3 stop at 0.300 s | 13.1, 18 |
| 23 | angle of the arm θ_1 within ±60 deg, soft | 172.729 (0.025) | 173.212 (0.022) | +0.280 % | 0.015 % | 0.48 s, 0.48 s | none | none | 5.9, 16 |
| 24 | angle of the pendulum θ_2 within 10 deg of the unstable equilibrium, hard, started there | 2.239 (0.046) | 2.234 (0.033) | -0.190 % | 2.040 % | 0.00 s, 0.00 s | none | none | 4.4, 16 |
| 25 | angle of the pendulum θ_2 within 10 deg of the unstable equilibrium, soft, started there | 2.246 (0.033) | none |  |  | 0.00 s, stops before | none | 3 of 3 stop at 0.015 s | 36.0, 100 |
| 26 | moving reference and every kind of constraint at once | 209.810 (0.130) | 209.771 (0.074) | -0.019 % | 0.062 % | 0.60 s, 0.60 s | none | none | 6.8, 19 |
| 27 | motor torque 20 % weaker than in the system model | 284.723 (0.181) | 282.959 (0.622) | -0.619 % | 0.219 % | 1.48 s, 1.27 s | none | none | 5.3, 17 |
| 28 | motor torque 20 % stronger than in the system model | 147.692 (0.016) | 147.967 (0.035) | +0.186 % | 0.024 % | 0.41 s, 0.41 s | none | none | 4.5, 18 |
| 29 | pendulum 15 % shorter than in the system model | 230.321 (0.091) | none |  |  | 0.77 s, stops before | none | 3 of 3 stop at 0.310 s | 12.9, 28 |
| 30 | pendulum 15 % longer than in the system model | 182.202 (0.028) | 182.071 (0.016) | -0.072 % | 0.015 % | 0.70 s, 0.70 s | none | none | 4.8, 18 |
| 31 | disturbance of 40 mN m | 170.983 (0.173) | 170.886 (0.186) | -0.057 % | 0.109 % | 0.49 s, 0.49 s | none | none | 4.7, 17 |
| 32 | disturbance of 60 mN m | none | none |  |  | 0.49 s, 0.49 s | 3 of 3 stop at 7.025 s | 3 of 3 stop at 7.035 s | 4.7, 17 |
| 33 | disturbance of 80 mN m | none | none |  |  | 0.49 s, 0.49 s | 3 of 3 stop at 7.020 s | 3 of 3 stop at 7.030 s | 4.7, 18 |

Figure `objective-rti-against-ipopt.png`, with the scripts (the folder is named at the end of this entry). It has the 24 cases in which both solvers go through all three repeats with θ_2 reaching the unstable equilibrium: one
point for each pair of closed-loop simulations, on the floor of its case. Its horizontal axis is linear within ±0.05 % and
logarithmic outside.

Figure `arm-square-wave-80.png`, in the same folder. Cases 7 and 8, first repeat: the angle of the arm θ_1 with each solver, without preview and with it, and the input without preview.

**Held against the predictions.**
- **Moving references: confirmed.** No controller stops and θ_2 stays near the unstable equilibrium. J with RTI is above
  IPOPT's by 0.004 to 0.15 %, above the floor in eleven of the twelve. The largest is the square wave of ±80 deg without
  preview, the one named beforehand, at 0.15 %.
- **Input within ±40 mN m: confirmed** (inside the floor).
- **Input within ±30 mN m: refuted.** J with RTI is 9.1 % above IPOPT's, the floor 0.02 %. The two swing-ups differ: the
  difference accrues between 0.5 and 1.5 s, θ_2 reaches the unstable equilibrium at +180 deg with IPOPT and at -180 deg with
  RTI, and the arm turns through two full turns in both (731 and 853 deg).
- **Input within -20 and 50 mN m: refuted.** J with RTI is 6.3 % below IPOPT's (floor 0.07 %); the difference accrues in the
  first 0.5 s. After the disturbance the pendulum falls and is swung up again one turn further, with both solvers; one of
  RTI's three repeats stops there, at 7.055 s.
- **Input within ±20 mN m (no prediction).** With IPOPT the input is at a bound at every sampling instant of the 10 s, the arm
  turns about thirty times (10 793 deg) and θ_2 stays between 0 and -81 deg; IPOPT converges at every OCP. With RTI θ_2 is
  near the unstable equilibrium from 1.65 s; after the disturbance the pendulum falls and is swung up again, and one repeat of
  three stops at 7.075 s.
- **Rate of change of the input within ±10 and ±5 mN m per sampling time: confirmed** (inside the floor). **Within ±2:
  undecided:** J spreads by 18 % over the repeats, and one repeat of three stops after the disturbance with each solver (IPOPT
  at 7.155 s, at its limit of 3000 Newton iterations; RTI at 7.180 s).
- **Hard state constraints: both stop, but in the swing-up, not after the disturbance.** With θ_1 within ±80 or ±60 deg both
  solvers stop at 0.300 s in all three repeats (IPOPT reports a point of local infeasibility; HPIPM its iteration limit or a
  step that became too small). With θ_2 within 10 deg, started at the unstable equilibrium, neither stops and J agrees inside
  the floor.
- **Soft state constraints: "neither stops" is refuted for θ_2, confirmed for θ_1.** θ_1 within ±80 deg: inside the floor.
  θ_1 within ±60 deg: J with RTI 0.28 % above (floor 0.015 %), the bound passed by 0.05 deg with IPOPT and 0.06 deg with RTI.
  θ_2 within 10 deg: IPOPT goes through; RTI stops at 0.015 s in all three repeats, at HPIPM's iteration limit (below).
- **Case 26, every kind at once:** inside the floor, no stops.

  | # | case | amount by which the true angle passes its bound, at most: IPOPT | RTI |
  |---|---|---|---|
  | 20 | angle of the arm θ_1 within ±80 deg, hard | arm 0.00 deg | arm 0.00 deg |
  | 21 | angle of the arm θ_1 within ±80 deg, soft | arm 0.00 deg | arm 0.00 deg |
  | 22 | angle of the arm θ_1 within ±60 deg, hard | arm 0.00 deg | arm 0.00 deg |
  | 23 | angle of the arm θ_1 within ±60 deg, soft | arm 0.05 deg | arm 0.06 deg |
  | 24 | angle of the pendulum θ_2 within 10 deg of the unstable equilibrium, hard, started there | pendulum 0.01 deg | pendulum 0.03 deg |
  | 25 | angle of the pendulum θ_2 within 10 deg of the unstable equilibrium, soft, started there | pendulum 0.02 deg | pendulum 0.00 deg |
  | 26 | moving reference and every kind of constraint at once | arm 0.00 deg, pendulum 0.02 deg | arm 0.00 deg, pendulum 0.15 deg |

- **Plant-model mismatch (no prediction).** The motor torque 20 % weaker than in the system model: J with RTI 0.6 % below
  (floor 0.2 %), θ_2 near the unstable equilibrium 0.2 s sooner. 20 % stronger: 0.19 % above (floor 0.02 %). The pendulum 15 %
  longer: 0.07 % below (floor 0.015 %). **15 % shorter: IPOPT goes through, RTI stops at 0.310 s in all three repeats** (below).
- **Larger disturbances (no prediction).** 40 mN m: inside the floor. 60 and 80 mN m: both solvers stop 0.02 to 0.035 s after
  the disturbance begins, in all three repeats (IPOPT reports a point of local infeasibility; RTI's trajectory is not finite).
- **Random initial states (no prediction; one closed-loop simulation each, so no floor).** Each cell: J, and from when θ_2
  is near the unstable equilibrium.

  | # | θ_1, θ_2 (deg); θ̇_1, θ̇_2 (deg/s) | β = 1: IPOPT | β = 1: RTI | RTI against IPOPT | β = 0: IPOPT | β = 0: RTI | RTI against IPOPT |
  |---|---|---|---|---|---|---|---|
  | 1 | -66.9, -0.3; 36.5, -339.3 | 194.206, from 0.52 s | 194.225, from 0.53 s | +0.010 % | 198.268, from 0.68 s | 198.221, from 0.68 s | -0.024 % |
  | 2 | -63.4, 154.2; -154.6, -266.6 | stops at 0.005 s (IPOPT: Infeasible_Problem_Detected) | stops at 0.010 s (HPIPM: iteration limit) |  | stops at 0.005 s (IPOPT: Infeasible_Problem_Detected) | stops at 0.015 s (the state or the prediction is not finite) |  |
  | 3 | 80.7, 43.9; -47.2, 8.2 | 112.385, from 0.38 s | 112.386, from 0.38 s | +0.001 % | 106.856, from 0.33 s | 106.859, from 0.33 s | +0.003 % |
  | 4 | 29.3, -80.9; -130.3, 207.4 | 96.848, from 0.32 s | 96.841, from 0.32 s | -0.006 % | 97.378, from 0.67 s | 97.108, from 0.45 s | -0.277 % |
  | 5 | 30.7, 4.5; 114.0, 35.3 | 170.653, from 0.49 s | 171.054, from 0.49 s | +0.235 % | 172.362, from 0.66 s | 172.014, from 0.65 s | -0.202 % |
  | 6 | 86.6, -106.4; 19.3, -11.8 | stops at 0.000 s (IPOPT: Infeasible_Problem_Detected) | stops at 0.000 s (IPOPT: Infeasible_Problem_Detected) |  | 95.499, from 0.52 s | 95.520, from 0.52 s | +0.021 % |
  | 7 | -26.4, 33.0; -95.3, 217.6 | 117.082, from 0.39 s | 117.080, from 0.39 s | -0.001 % | 117.174, from 0.38 s | 117.222, from 0.38 s | +0.040 % |
  | 8 | 66.1, -133.6; -11.9, -160.5 | stops at 0.000 s (IPOPT: Infeasible_Problem_Detected) | stops at 0.000 s (IPOPT: Infeasible_Problem_Detected) |  | stops at 0.000 s (IPOPT: Infeasible_Problem_Detected) | stops at 0.000 s (IPOPT: Infeasible_Problem_Detected) |  |
  | 9 | -75.0, 142.5; -25.2, -253.7 | stops at 0.000 s (IPOPT: Infeasible_Problem_Detected) | stops at 0.000 s (IPOPT: Infeasible_Problem_Detected) |  | 77.234, from 0.52 s | 78.896, from 0.53 s | +2.152 % |
  | 10 | 31.2, -107.2; 144.5, -203.7 | stops at 0.000 s (IPOPT: Infeasible_Problem_Detected) | stops at 0.000 s (IPOPT: Infeasible_Problem_Detected) |  | stops at 0.000 s (IPOPT: Infeasible_Problem_Detected) | stops at 0.000 s (IPOPT: Infeasible_Problem_Detected) |  |
  | 11 | -84.0, -107.7; -55.5, -22.4 | stops at 0.000 s (IPOPT: Infeasible_Problem_Detected) | stops at 0.000 s (IPOPT: Infeasible_Problem_Detected) |  | 97.026, from 0.66 s | 97.029, from 0.66 s | +0.003 % |
  | 12 | 73.1, 71.0; -57.8, -347.8 | 92.588, from 0.30 s | 92.598, from 0.30 s | +0.010 % | 89.121, from 0.57 s | 89.837, from 0.57 s | +0.803 % |

  With beta = 1 six of the twelve go through with both solvers, J within 0.24 %; five stop at the first OCP, which is IPOPT's
  with either solver (issue #37); one stops within the first three sampling instants with both. With beta = 0 nine go through,
  seven of them within 0.28 % and two with RTI 0.8 and 2.2 % above; two stop at the first OCP and the same one within three
  sampling instants.

**CPU time of RTI with constraints active: "up to 3 ms on average" confirmed, "no median over 5 ms" refuted.** The four cases
with the most QP iterations among those whose first repeat goes through; that repeat five times, one closed-loop simulation at
a time, Python's garbage collector off; one OCP after the first.

| case | mean of the medians of each OCP over the five | largest of those medians | medians over 5 ms | mean over one simulation, least to largest | OCPs over 5 ms in one simulation | QP iterations: mean, largest | QP iterations at the medians over 5 ms |
|---|---|---|---|---|---|---|---|
| 26: moving reference and every kind of constraint at once | 2.56 ms | 6.8 ms | 11 of 1999 | 2.82 to 3.01 ms | 4.6 to 6.6 % | 6.8, 19 | 19, 18, 16, 18, 17, 14, 13, 11, 14, 15, 16 |
| 19: rate of change of the input within ±2 mN m per sampling time | 2.16 ms | 6.1 ms | 2 of 1999 | 2.40 to 2.51 ms | 2.8 to 4.1 % | 8.4, 23 | 19, 13 |
| 16: input within -20 and 50 mN m | 1.90 ms | 5.6 ms | 1 of 1999 | 2.03 to 2.46 ms | 1.9 to 3.7 % | 7.8, 19 | 12 |
| 15: input within -20 and 20 mN m | 1.69 ms | 3.6 ms | 0 of 1999 | 1.89 to 2.10 ms | 2.1 to 2.8 % | 6.3, 16 | none |

- Without active constraints the same measure gave 1.42 ms and a largest median of 3.3 ms (the entry on the one OCP, above).
- The medians over 5 ms are at QPs of 11 to 19 iterations; the mean is 6 to 8.
- Over all of the test's 187 168 QPs: 5.4 iterations on average, 14 at the 99th percentile. IPOPT: 3.1 Newton iterations per
  OCP after the first on average, 13 at the 99th percentile.

**The stops that RTI alone has are of two kinds.**
1. *HPIPM runs to its iteration limit at the right answer* (case 25, the soft constraint on θ_2, at its third QP, 0.015 s).
   - HPIPM's step there equals qpOASES's: to 3e-15 in the states, 3e-17 N m in the inputs, 4e-19 in the slack variables.
   - With qpOASES as the QP solver the same closed loop goes through 1 s with a disturbance of 20 mN m; θ_2 is at most
     10.01 deg from the unstable equilibrium.
   - HPIPM's settings changed one at a time: each of its four tolerances at 1e-6, and an iteration limit of 1000: it stops
     at 0.015 s as before. Its stand-in for "no bound" at 1e5 in place of `config.py`'s 1e6: it goes through that 1 s, and
     through the 10 s of the second pass below.
2. *The SQP step grows from one sampling instant to the next until the trajectory is not finite* (case 29, the pendulum 15 %
   shorter, at 0.310 s; cases 15 and 16 after the disturbance, at 7.075 and 7.055 s).
   - HPIPM reports every one of these QPs solved. In case 29, from 0.245 to 0.300 s, the largest change of a predicted angle
     in one step is 4, 3, 3, 9, 17, 10, 14, 17, 29, 53, 234 and 5005 deg, and the objective function of the trajectory goes
     from 26 to 200 318. In case 16, second repeat: 1.5 deg at the first sampling instant after the disturbance begins, then
     3, 8, 14, 26, 48, 190 and 1250 deg.
   - RTI takes each SQP step whole: it has no line search. IPOPT, which has one, goes through case 29.
   - Not examined: the stops after disturbances of 60 and 80 mN m, which both solvers have.

Neither is repaired in this branch.

**HPIPM's stand-in for "no bound", 1e5 in place of 1e6: a second pass,** the first repeat of all 57 cases with RTI. CasADi's
text for the option: "Replace infinities by this amount [default: 1e8]"; an absent bound reaches HPIPM as a bound at that value.

| # | case | J with 1e6 | J with 1e5 | 1e5 against 1e6 | inputs apart, at most | stops with 1e6 | stops with 1e5 |
|---|---|---|---|---|---|---|---|
| 9 | reference of the arm: ramp 180 deg/s | 200.346 | 200.390 | +0.022 % | 9.93 mN m | none | none |
| 14 | input within -30 and 30 mN m | 528.515 | 537.077 | +1.620 % | 60.00 mN m | none | none |
| 15 | input within -20 and 20 mN m | 678.697 | 674.527 | -0.614 % | 40.00 mN m | none | none |
| 16 | input within -20 and 50 mN m | 369.238 | 295.481 until its stop |  | 70.00 mN m | none | at 7.060 s |
| 18 | rate of change of the input within ±5 mN m per sampling time | 190.461 | 190.547 | +0.045 % | 10.70 mN m | none | none |
| 19 | rate of change of the input within ±2 mN m per sampling time | 446.773 | 433.293 | -3.017 % | 50.07 mN m | none | none |
| 24 | angle of the pendulum θ_2 within 10 deg of the unstable equilibrium, hard, started there | 2.216 | 2.235 | +0.855 % | 36.59 mN m | none | none |
| 25 | angle of the pendulum θ_2 within 10 deg of the unstable equilibrium, soft, started there | 0.000 until its stop | 2.218 |  | 0.00 mN m | at 0.015 s | none |

The other 49 cases: the same stops; J within 0.018 %; inputs apart by at most 16.5 mN m.
QP iterations over all cases: mean 5.26 with 1e6, 5.24 with 1e5.

- The stop of case 25 is gone, and J is then 2.218 against IPOPT's 2.246 (0.033).
- In case 16 this repeat stops at 7.060 s, where it went through with 1e6; with 1e6 another of the three repeats stopped there.
- In case 14 J moves by 1.6 %, the floor being 0.02 %: a third swing-up, θ_2 reaching +180 deg as with IPOPT.
- So the value is not neutral: where the swing-up is long, it changes the closed loop by more than the repeats do.

**Not known.**
- Why HPIPM does not meet its convergence test at the third QP of case 25 with the stand-in at 1e6, and does with 1e5. Through
  CasADi HPIPM returns its status and its number of iterations, not its residuals. The experiment that would tell: HPIPM
  called on that QP outside CasADi, its residuals printed at each iteration.
- Why, with the input within ±20 mN m, IPOPT's closed loop turns the arm and never swings the pendulum up, and RTI's swings it up.
- Why the swing-ups with the input within ±30 mN m differ by 9 %. It is not the start: the repeats spread by 0.02 %.
- Whether a line search would end the stops of the second kind.
- How far the random initial states' numbers hold: they are single closed-loop simulations.

**Filed** in dim-sous/Furuta-Pendulum: the first kind of stop as issue #45, the second as #46, IPOPT's closed loop with the
input within ±20 mN m as #47, the CPU time as a comment on #26. Each issue gives one command of the Lab; the three
commands were run before filing, with IPOPT and with RTI, and do what their issues say.

(Scripts, tables and figures in `studies/one-ocp-2026-12-26/stress-test/`, beside this file in project-notes.)

## 2026-12-31: the estimated length factor when another model parameter is wrong, with the NMPC (the 18 left on 2026-12-23)

**Question.** One number for each simulated plant: the EKF's estimate s of the factor on the pendulum's length at t = 8 s. The
pendulum's length is right, so s should be 1, and one other model parameter of the simulated plant is 30 % off. Beside it:
whether the NMPC, which predicts with that estimate, stabilizes the pendulum. This finishes the entry of 2026-12-23 "the length
state when something else is wrong", which had the energy swing-up + PID only.

**Conditions.** Main at `d7cf8b5`, RunLab 1.31.0, this laptop. The NMPC with IPOPT under output feedback; "Estimate length
factor" on at its defaults (initial standard deviation 0.3, not updated within 20 deg of the unstable equilibrium); the weight
of the terminal cost beta = 0, as on 2026-12-23 (the default has been 1 since); every other setting at its default. From the
stable equilibrium at rest, 8 s, a disturbance of 5 mN m lasting 0.02 s at 5 s.
- *The simulated plants:* the factor on the motor torque, the pendulum's mass, or the friction (the viscous, Coulomb and
  breakaway torques of both joints together), times 0.7 or times 1.3; and the plant with no parameter off, as the reference.
- *Repeats:* three for each plant, θ_2 at the start moved by 0, 1e-6 and 2e-6 rad. 21 closed-loop simulations, one at a time,
  saved in the pendulum's `results/simulation/` as `mismatch-nmpc-<plant>-alpha0-<the shift in deg>`.
- *Stabilized,* as on 2026-12-23: the state stays finite, and the angle of the pendulum θ_2 stays within 5 deg of the unstable
  equilibrium from 4 s to 5 s and from 7 s to 8 s, and within 90 deg of it from 5 s on.
- *The floor:* the spread over the three repeats of a plant. It is at most 0.0005 in s at 8 s, 0.11 deg in the largest angle
  after the disturbance, and 0.005 s in the time at which θ_2 is first within 2 deg of the unstable equilibrium.

**Predictions, said before the simulations,** from the record of 2026-12-23 with the energy swing-up + PID (s at 8 s there:
motor torque 1.11 and 0.80, mass 0.77 and 1.17, friction 0.98 and 1.03).
- s ends on the same side of 1 as there: more than 0.10 away with the motor torque or the mass off, within 0.05 with the
  friction off.
- The pendulum is stabilized in 3 of 3 with the friction off and in 0 of 3 with the mass times 1.3, as with the NMPC and the
  nominal length on 2026-12-23. No prediction for the motor torque and for the mass times 0.7.

**The results.** A range is over the three repeats.

| simulated plant | s at 8 s | s, range at the times read | s constant from | stabilized | θ_2 within 2 deg of the unstable equilibrium: first, for good | the arm's furthest angle from its start | largest angle of θ_2 from the unstable equilibrium after the disturbance | RMS estimation error of θ̇_2, first second |
|---|---|---|---|---|---|---|---|---|
| no parameter off | 0.999 | 0.99 to 1.00 | 0.48 s | 3 of 3 | 0.52 s, 0.96 s | 90 deg | 2.5 to 2.6 deg | 2.0 deg/s |
| motor torque times 0.7 | 0.975 | 0.70 to 1.09 | 0.82 s | 3 of 3 | 0.89 s, 1.56 s | 134 deg | 3.4 deg | 20.5 to 20.6 deg/s |
| motor torque times 1.3 | 0.922 | 0.92 to 1.10 | 0.36 s | 3 of 3 | 0.59 s, 0.59 s | 77 deg | 2.4 to 2.5 deg | 13.0 deg/s |
| mass times 0.7 | 0.865 | 0.87 to 1.03 | 0.40 s | 3 of 3 | 0.63 s, 1.19 s | 93 deg | 4.2 to 4.3 deg | 6.7 to 6.8 deg/s |
| mass times 1.3 | 1.132 | 0.97 to 1.13 | never | 0 of 3 | never | 1317 to 1328 deg | never near it | 9.3 deg/s |
| friction times 0.7 | 0.975 | 0.97 to 1.01 | 0.42 s | 3 of 3 | 0.69 s, 1.10 to 1.12 s | 82 deg | 2.6 to 2.7 deg | 3.1 to 3.2 deg/s |
| friction times 1.3 | 1.002 | 0.99 to 1.03 | 1.49 s | 3 of 3 | 1.56 s, 2.16 s | 1103 deg | 2.5 to 2.6 deg | 3.5 deg/s |

(s read at 0.05, 0.1, 0.2, 0.3, 0.5, 1, 2, 4, 5, 5.5 and 8 s, as on 2026-12-23. The filter's own standard deviation of s at 8 s
is 0.0005 to 0.0026.)

- s with the mass off: **confirmed.** It ends 13 % low and 13 % high.
- s with the motor torque off: **refuted.** Times 0.7 it ends 2.5 % below 1, where the record with the PID ended 11 % above.
  Times 1.3 it ends 8 % below 1, inside the 0.10.
- s with the friction off: **confirmed.** It ends 2.5 % low and 0.2 % high.
- Stabilization: **confirmed** where it was predicted. Where it was not: 3 of 3 with the motor torque off, both ways, and with
  the mass times 0.7.
- What the charts show. In every simulation that is stabilized, s moves during the swing-up and is constant from the sampling
  instant at which θ_2 first comes within 20 deg of the unstable equilibrium, where the filter stops updating it: s keeps the
  value it had at that instant. With the motor torque times 0.7 it had ranged from 0.70 to 1.09 in the 0.8 s before. With the
  mass times 1.3, θ_2 never comes closer than 58 deg to the unstable equilibrium after the first 0.3 s, s is never held, and
  the arm goes on turning one way: 3.7 turns in 8 s.
- **Unexpected:** with the friction times 1.3 the arm turns three times (1103 deg at its furthest) before θ_2 is within 2 deg
  at 1.56 s, and it ends three whole turns from its start, at -1080 deg. With no parameter off the arm goes 90 deg and θ_2 is
  there at 0.52 s. Not explained. The experiment that would tell whether the estimate has a part in it: the same plant with
  "Estimate length factor" off.
- The NMPC that predicts with the estimate stabilizes the pendulum in the same plants as the NMPC with the nominal length did
  on 2026-12-23, on the code of that day: motor torque 3 of 3 each, mass times 1.3 0 of 3, mass times 0.7 and friction 1 of 1
  each.

**Checks.**
- A case with a known answer: with no parameter off, the largest angle after the disturbance is 2.5 to 2.6 deg and s ends 0.1 %
  below 1. The entries of 2026-12-23 have 2.5 to 2.6 deg (before the hold) and -0.10 % at 40 s (with it), so the code of today
  with beta = 0 gives at this condition what the code of that day gave.
- The integration step of the simulated plant and of the EKF halved (8 RK4 steps per ms for 4), one closed-loop simulation
  for each plant: s at 8 s moves by at most 0.001 (mass times 1.3) and by at most 0.0001 in the other six; the largest angle
  after the disturbance by at most 0.07 deg; the time at which θ_2 is first within 2 deg by at most 0.003 s; stabilized or not
  is the same in all seven.
- The solver converged at every OCP of the 21: no record has a failed check. The residual of the energy balance is at most
  5e-12 J.

**Not known.**
- Whether predicting with the estimate costs the NMPC anything in these plants. No closed-loop simulation with "Estimate
  length factor" off was made on the code of today; the same 18 with it off would tell, in about 8 minutes.
- Why the arm turns three times with the friction times 1.3.
- The same with beta = 1, the default of today.

**Scripts.** `studies/length-mismatch-2026-12-31/`, beside this file in project-notes: `make.py` makes the 21 with the
pendulum's own command, `read.py` prints the numbers above from the records, `halve.py` is the check with the integration
step halved.

## 2026-12-31: the EKF's prediction step at 4 integration steps, and the smoothed Coulomb friction

**How it came up.** The prototype of the test that holds the EKF to the maths page (the pendulum's
`docs/design/03-the-ekf-against-the-maths-page.md`) made mistakes on purpose in the estimator. One of them: one integration
step of RK4 per sampling time in place of four. The estimate moved by 4 % of a standard deviation. On a smooth system model
RK4 gives about a ten-millionth (the right column of the table below).

**Question.** One number for each count n of integration steps per sampling time: the largest difference, over the four
states and the 13 sampling instants, between the estimate with n integration steps and the estimate with 256, in the
standard deviations that the filter itself gives the estimate.

**Prediction, said before the measurement.** The smoothed sign function of the Coulomb friction is the cause. Then the
difference at 4 integration steps falls to RK4's own level when the Coulomb friction of the EKF's system model is set to
zero. A difference that stays would show the prediction wrong.

**Conditions.** The pendulum's branch `ekf-settings-typed-once` at `87e847e`, this laptop. The estimator alone, no closed
loop, both of its switches off.
- *Its settings,* those of the proposed test: spectral densities of the process noise 5e-9 (arm) and 2e-9 (pendulum)
  (N m)² s; variances of the measurement noise 1.2e-6 and 6e-7 rad²; initial standard deviations 0.002 rad and 0.6 rad/s.
- *The friction of its system model:* the arm's viscous 9.9945e-4 N m s/rad and Coulomb 1.1141e-4 N m, the sign function
  smoothed over 0.01 rad/s; the pendulum's viscous. In the second column the Coulomb torque is zero.
- *The record:* 13 sampling instants of 1 ms, made by the same system model with the pendulum 10 % longer, from
  θ_1 = 0.1 rad, θ_2 = 143 deg, θ̇_1 = 0.5 rad/s, θ̇_2 = 9 rad/s; the motor torque drawn within ±0.05 N m and a torque on the
  joint of the pendulum within ±0.01 N m, each constant over a sampling time; the measurements quantized. Seed 1.
- One record: one sample. No floor was measured.

**The results.**

| integration steps per sampling time | with the Coulomb friction | with the Coulomb friction at zero |
|---|---|---|
| 1 | 2.7e-2 | 2.6e-7 |
| 2 | 7.9e-3 | 1.7e-8 |
| 4, the loop's | 4.9e-3 | 1.1e-9 |
| 8 | 1.3e-4 | 6.2e-11 |
| 16 | 5.6e-7 | 4.1e-12 |
| 64 | 1.7e-9 | 4.6e-12 |

- **Confirmed.** With the Coulomb friction at zero, each halving of the integration step divides the difference by about 16,
  which is RK4's order 4, down to the floor of the arithmetic, 4e-12. At the loop's 4 integration steps the estimate is
  converged to a billionth of a standard deviation.
- With the Coulomb friction, the estimate at 4 integration steps is 0.5 % of a standard deviation from the converged one. In
  the angular velocity of the arm θ̇_1 that is 1.2e-3 rad/s. The fall of order 4 begins only from 16 integration steps on.
- Where the estimate of θ̇_1 is in this record: 0, -0.02, 0.045, -0.098 and 0.014 rad/s at the first five sampling instants,
  then 0.36 rad/s and more. It starts in the middle of the smoothing, by the filter's start with zero angular velocities,
  and stays within 0.1 rad/s of it for five sampling instants.

**Not known.**
- The same in a closed-loop simulation, with the EKF's count of integration steps changed alone. The entry of 2026-12-31
  above halved the integration step of the simulated plant and of the EKF together, in seven closed-loop simulations with
  the NMPC: the estimated length factor at 8 s moved by at most 0.001, and the largest angle after the disturbance by at
  most 0.07 deg.
- Whether the numerical integration of the simulated plant, with its Stribeck friction and the same 4 integration steps,
  shows the same.
- Other records. In this one the input changes at every sampling instant, by up to 0.1 N m.

**Nothing was changed for it.** The test that is proposed holds the code to the count of integration steps that the maths
page states.

**Scripts.** `studies/ekf-against-the-maths-page-2026-12-31/`, beside this file in project-notes: `integration_steps.py`
and its output `integration_steps.log`.

## 2026-12-31: what predicting with the estimated length factor changes for the NMPC, when another model parameter is wrong

**Question.** For each simulated plant of the entry "the estimated length factor when another model parameter is wrong, with the
NMPC" of this date: what changes when "Estimate length factor" is off, so that the NMPC predicts with the nominal length of the
pendulum and not with the EKF's estimate s? Three numbers for each plant, beside whether the pendulum is stabilized: the time
from which the angle of the pendulum θ_2 stays within 2 deg of the unstable equilibrium, the largest angle of θ_2 from the
unstable equilibrium after the disturbance, and the arm's furthest angle from its start. That entry left two points as not
known: whether predicting with the estimate costs the NMPC anything, and whether the estimate has a part in the arm turning three
times with the friction times 1.3.

**Conditions.** As in that entry, with "Estimate length factor" off: the NMPC with IPOPT under output feedback, the weight of
the terminal cost beta = 0, every other setting at its default; from the stable equilibrium at rest, 8 s, a disturbance of
5 mN m lasting 0.02 s at 5 s; the same seven simulated plants and the same three repeats of each (θ_2 at the start moved by 0,
1e-6 and 2e-6 rad). 21 closed-loop simulations, one at a time, 10 to 16 s each, saved in the pendulum's `results/simulation/` as
`mismatch-lengthoff-nmpc-<plant>-alpha0-<the shift in deg>`.
- *The code:* the pendulum's branch `ekf-against-the-maths-page` at `eb84e2a`, RunLab 1.31.0, this laptop. The records with the
  estimate on were made on main at `d7cf8b5`. The ten Python files of `eb84e2a` are those of step 2.3 of issue #41, and on those
  the 21 records with the estimate on were repeated and came back with the same values (the pendulum's pull request #55).
- *Stabilized* as in that entry.
- *The floor* of a difference between the two sets: the larger of the two ranges over the three repeats, and beside it what the
  number moves when the integration step is halved (under "Checks").

**Predictions, said before the simulations.**
1. The pendulum is stabilized in the same plants as with the estimate on: all but the mass times 1.3. From the record of
   2026-12-23 for the NMPC with the nominal length.
2. With no parameter off, the largest angle after the disturbance stays 2.5 to 2.6 deg, the value of 2026-12-23.
3. With the friction times 1.3 the arm again turns more than one whole turn. Basis: s stayed within 3 % of 1 in that plant, as
   it did with the friction times 0.7, where the arm did not turn.
4. No prediction for how the time and the largest angle after the disturbance move with the motor torque or the mass off. That
   part is exploration.

**The results.** In each cell: "Estimate length factor" on, then off. A range is over the three repeats.

| simulated plant | stabilized | θ_2 within 2 deg of the unstable equilibrium for good [s] | largest angle of θ_2 from the unstable equilibrium after the disturbance [deg] | the arm's furthest angle from its start [deg] | RMS estimation error of θ̇_2, first second [deg/s] |
|---|---|---|---|---|---|
| no parameter off | 3 of 3, 3 of 3 | 0.96, 0.96 | 2.51 to 2.58, 2.51 to 2.53 | 90, 91 | 2.0, 1.8 to 1.9 |
| motor torque times 0.7 | 3 of 3, 3 of 3 | 1.56, 1.06 | 3.38 to 3.42, 3.22 to 3.31 | 134, 85 | 20.5 to 20.6, 13.0 |
| motor torque times 1.3 | 3 of 3, 3 of 3 | 0.59, 0.58 | 2.44 to 2.46, 2.25 to 2.29 | 77, 74 | 13.0, 9.6 |
| mass times 0.7 | 3 of 3, 3 of 3 | 1.19, 0.66 | 4.19 to 4.30, 3.49 to 3.53 | 93, 77 | 6.7 to 6.8, 3.9 to 4.0 |
| mass times 1.3 | 0 of 3, 0 of 3 | never, never | never near it, never near it | 1317 to 1328, 120 (in 1.38 s) | 9.3, 4.6 |
| friction times 0.7 | 3 of 3, 3 of 3 | 1.10 to 1.12, 0.69 | 2.65 to 2.67, 2.57 to 2.60 | 82, 80 | 3.1 to 3.2, 2.8 |
| friction times 1.3 | 3 of 3, 3 of 3 | 2.16, 3.36 to 3.37 | 2.47 to 2.57, 2.51 to 2.59 | 1103, 1466 to 1468 | 3.5, 3.5 |

The figure of the first three numbers, every repeat its own mark, is `on-and-off.png` in the study folder named under
"Scripts".

- Prediction 1, stabilized: **confirmed.** The count is the same in all seven plants. With the mass times 1.3 the two sets fail
  in different ways. With the estimate on, the closed-loop simulation runs its 8 s and the arm goes on turning. With it off, the
  NMPC's OCP at t = 1.380 s does not converge (IPOPT: "Infeasible_Problem_Detected"), the controller gives no input from there,
  and the closed-loop simulation ends at 1.38 s, in each of the three repeats. Until then θ_2 had come within 39 deg of the
  unstable equilibrium, at 1.115 s.
- Prediction 2, no parameter off: **confirmed.** 2.51 to 2.53 deg.
- Prediction 3, the arm with the friction times 1.3: **confirmed.** With the estimate off the arm turns four times: 1466 to
  1468 deg at its furthest, and it ends four whole turns from its start, at -1440 deg. That is one turn more than with the
  estimate on. So the estimate is not what makes the arm turn in this plant.
- No prediction was made for the rest. What was measured:
  - *The time from which θ_2 stays within 2 deg.* With the estimate on it is 0.4 to 0.5 s later in three plants (motor torque
    times 0.7, mass times 0.7, friction times 0.7), the same within 0.01 s in two (no parameter off, motor torque times 1.3), and
    1.2 s earlier in one (friction times 1.3). The floor is at most 0.024 s.
  - In the three plants where it is later, θ_2 is first within 2 deg at 0.89 s with the estimate on and 0.79 s with it off
    (motor torque), 0.63 and 0.66 s (mass), 0.69 and 0.69 s (friction). With the estimate on, θ_2 then leaves the 2 deg again
    before it stays. With the estimate off and the mass or the friction times 0.7, it stays from the first time.
  - *The largest angle after the disturbance.* With the estimate on it is 0.7 deg larger with the mass times 0.7, and 0.2 deg
    larger with the motor torque times 1.3. In the other four stabilized plants the difference is at most 0.13 deg, and that
    is **undecided**: the range over the repeats is up to 0.11 deg, and halving the integration step moves the number by up to
    0.10 deg.
  - *The RMS estimation error of the angular velocity of the pendulum θ̇_2 in the first second* is smaller with the estimate
    off in the four plants with the motor torque or the mass off, by a quarter to a half.
- What the charts show, with the friction times 1.3 ("Arm angle θ" and "Upright error"). With the estimate on, the pendulum
  comes within about 50 deg of the unstable equilibrium and falls back, twice, and is at the unstable equilibrium at 1.56 s;
  the arm is at -1100 deg by 2 s and settles at -1080 deg. With the estimate off, the pendulum falls back four times and is
  there at 2.84 s; the arm is at -1468 deg at 3.2 s and settles at -1440 deg.
- Measured beside it, and not an explanation: the share of the first 3 s in which the motor torque is at its limit of 0.05 N m.
  It is 0.16 with no parameter off, in both sets. With the friction times 1.3 it is 0.50 with the estimate on and 0.90 with it
  off. With the mass times 1.3 it is 0.90 with the estimate on, and 0.92 of the 1.38 s with it off. In the other four plants it
  is 0.12 to 0.28.

**Checks.**
- A case with a known answer: with no parameter off, the largest angle after the disturbance is 2.5 deg in both sets, and the
  entries of 2026-12-23 have 2.5 to 2.6 deg.
- The integration step of the simulated plant and of the EKF halved (8 RK4 steps per ms for 4), one closed-loop simulation for
  each plant with the estimate off: the largest angle after the disturbance moves by at most 0.10 deg (friction times 0.7), the
  time from which θ_2 stays within 2 deg by at most 0.008 s, the arm's furthest angle by at most 2 deg. Stabilized or not is
  the same in all seven, and with the mass times 1.3 the solver stops at the same OCP, at t = 1.380 s.
- The solver converged at every OCP of 18 of the 21 records. The three others are those with the mass times 1.3, said above:
  each record names the OCP and counts two failed checks. The residual of the energy balance is at most 8e-12 J.

**Not known.**
- Why the arm turns with the friction times 1.3: three times with the estimate, four without it.
- Why predicting with the estimate delays the time from which θ_2 stays within 2 deg in three plants, and why it brings that
  time forward with the friction times 1.3.
- The same with beta = 1, the default of today; with a model parameter off by another amount than 30 %; with the real-time
  iteration in place of IPOPT.

**Scripts.** `studies/length-mismatch-2026-12-31/`, beside this file in project-notes: `make_off.py` makes the 21 with the
pendulum's own command (`make_off.log`), `compare.py` holds the two sets side by side (`compare.log`, `compare.json`),
`figure_off.py` draws `on-and-off.png` from `compare.json`, and `halve.py` with the word `make_off` is the check with the
integration step halved (`halve_off.log`).

## 2026-12-31: why the arm turns whole turns when the friction of the simulated plant is higher than in the system model

**Question.** The entry before this one left as not known why the arm turns three or four whole turns before the pendulum is
stabilized when the friction of the simulated plant is 30 % high. Three questions here, each answered by two numbers: the arm's
furthest angle from its start, and the time at which the angle of the pendulum θ_2 is first within 2 deg of the unstable
equilibrium.
1. From which friction on does the arm turn? The friction of both joints of the simulated plant is raised in steps from 1.0 to
   1.3 times.
2. The friction of which joint does it? The friction of one joint alone is 1.3 times.
3. Is it that the friction is high, or that it is higher than in the system model? The friction of the plant is 1.3 times and
   the friction in the system model is 1.3 times as well: in the system model of the NMPC and of the EKF, then in each alone.

**Conditions.** As the set with "Estimate length factor" off of the entry before this one: the NMPC with IPOPT under output
feedback, the weight of the terminal cost beta = 0, "Estimate length factor" off, every other setting at its default; from the
stable equilibrium at rest, 8 s, a disturbance of 5 mN m lasting 0.02 s at 5 s; three repeats of each condition (θ_2 at the
start moved by 0, 1e-6 and 2e-6 rad). One closed-loop simulation lasts 30 s in place of the 8 s, and is made once.
- *The friction of the simulated plant times f:* the three friction torques of a joint (viscous, Coulomb, breakaway) times f;
  the breakaway speed stays. The rows "times 1.0" and "times 1.3" are the records of the entry before this one.
- *The friction in a system model times 1.3:* the same three numbers of the model's friction (the pendulum's `config.EKF`)
  times 1.3. The model keeps its own identified values and has no Stribeck peak, so with 1.3 it stands to the plant with 1.3 as
  it stands to the plant with no parameter off. The model's friction is not on the "New run" form, and the bench hands one
  friction to the NMPC and to the EKF. These records are made in the running program, with no file changed. Their settings do
  not say what was changed, so they are kept outside the pendulum's `results/simulation/` and are not in the Lab.
- *The code:* the pendulum's branch `ekf-against-the-maths-page` at `eb84e2a`, not dirty, RunLab 1.31.0, this laptop. 33
  closed-loop simulations, one at a time, and 11 more for the check with the integration step halved. About ten had been
  offered; each condition is made three times, as in the entries before.
- *Stabilized* as in the two entries before this one.
- *An approach that falls back:* the pendulum comes towards the unstable equilibrium, stops short of it and goes back. Counted
  as a local minimum of the angle of θ_2 from the unstable equilibrium that stands out by 40 deg, before θ_2 is first within
  2 deg.
- *The floor* of a number: its range over the three repeats, and beside it what the number moves when the integration step is
  halved (under "Checks").

**Predictions.** Predictions 1 to 3 were drafted before the first closed-loop simulation and were **not said to the developer
before it**, against the order that had been offered ("I say a prediction first"). They stand here as drafted; that they came
first can be checked only in the record of the session. Predictions 4 to 6 were said in the chat before their simulations,
when the results of 1 to 3 were known.
1. *The friction in steps.* The arm's furthest angle and the time at which θ_2 is first within 2 deg both grow with the
   friction, and whole turns of the arm begin somewhere between 1.0 and 1.3 times. No prediction of where.
2. *One joint alone.* The arm turns whole turns with the friction of the arm's joint alone times 1.3, and makes none with the
   friction of the pendulum's joint alone times 1.3. Basis: in the swing-up with no parameter off, the friction of the arm's
   joint takes 94 % of the energy that friction takes (0.0365 J of 0.0387 J, until θ_2 is first within 2 deg).
3. *The friction times 1.3 in the plant and in the system model of the NMPC and of the EKF.* No whole turn of the arm, and θ_2
   within 2 deg before 1 s. Basis: the record with no parameter off, in which the system model is as right as it is here.
4. *The same friction in the system model of the NMPC alone.* No whole turn of the arm, and θ_2 within 2 deg before 1 s.
5. *The same friction in the system model of the EKF alone.* At least one whole turn of the arm, and θ_2 first within 2 deg
   after 1 s. Basis of 4 and 5: in the records with the friction times 1.3, the EKF's estimate of the angular velocity of the
   arm θ̇_1 is never more than 0.5 rad/s from the true one, while the arm moves at up to 29 rad/s.
6. *The friction times 1.1, for 30 s.* θ_2 is never within 2 deg. Basis: in the 8 s the pendulum came towards the unstable
   equilibrium 13 times, every 0.58 s on average, and stopped 20 to 28 deg short each time.

**The results.** A range is over the three repeats. The arm turns in the negative direction in every row.

| friction of the simulated plant | friction in the system model | stabilized | θ_2 first within 2 deg of the unstable equilibrium [s] | θ_2 within 2 deg for good [s] | the arm's furthest angle from its start [deg] | the arm at the end [turns from its start] | approaches that fall back | share of the first 3 s with the motor torque at a limit |
|---|---|---|---|---|---|---|---|---|
| both joints times 1.0 | as it is | 3 of 3 | 0.52 | 0.96 | 91 | 0 | 0 | 0.16 |
| both joints times 1.05 | as it is | 3 of 3 | 0.56 | 0.94 | 92 | 0 | 0 | 0.22 |
| both joints times 1.1 | as it is | 0 of 3 | never | never | 7436 to 7468 | 20.7, still turning | 13 | 0.97 to 0.98 |
| both joints times 1.15 | as it is | 0 of 3 | never | never | 7157 to 7194 | 19.9 to 20.0, still turning | 13 | 0.98 |
| both joints times 1.2 | as it is | 0 of 3 | never | never | 7014 to 7060 | 19.5 to 19.6, still turning | 14 | 0.98 |
| both joints times 1.25 | as it is | 3 of 3 | 1.51 | 2.12 | 1101 | 3 | 2 | 0.48 |
| both joints times 1.3 | as it is | 3 of 3 | 2.84 | 3.36 to 3.37 | 1466 to 1468 | 4 | 4 | 0.89 to 0.90 |
| the arm's joint alone times 1.3 | as it is | 3 of 3 | 2.21 to 2.22 | 2.90 to 2.91 | 1461 | 4 | 3 | 0.68 |
| the pendulum's joint alone times 1.3 | as it is | 3 of 3 | 0.69 | 1.46 | 379 | 1 | 0 | 0.18 |
| both joints times 1.3 | times 1.3, in the NMPC's and in the EKF's | 3 of 3 | 0.56 | 0.95 to 0.96 | 83 | 0 | 0 | 0.20 |
| both joints times 1.3 | times 1.3, in the NMPC's alone | 3 of 3 | 0.56 | 0.95 | 83 | 0 | 0 | 0.20 |
| both joints times 1.3 | times 1.3, in the EKF's alone | 3 of 3 | 2.84 | 3.43 to 3.44 | 1465 to 1466 | 4 | 4 | 0.91 |

The figure of the two numbers, every repeat its own mark, is `arm-turns.png` in the study folder named under "Scripts".

- Prediction 1, the friction in steps. That whole turns begin between 1.0 and 1.3 times: **confirmed.** With 1.05 the arm's
  furthest angle is 92 deg, and with 1.1 the arm turns. That both numbers grow with the friction: **refuted, and not
  expected.** With the friction times 1.1, 1.15 and 1.2 the pendulum is not stabilized within the 8 s at all, in nine
  closed-loop simulations of nine: θ_2 is never within 2 deg, and the arm turns about 20 times and is still turning at 8 s.
  With 1.25 and 1.3 the pendulum is stabilized, after 3 and 4 turns of the arm. So the three frictions in the middle give a
  worse result than the two above them.
- Prediction 2, one joint alone. The arm's joint: **confirmed.** The arm turns four times, as with both joints, and θ_2 is
  first within 2 deg at 2.2 s where both joints give 2.8 s. The pendulum's joint: **refuted.** The arm makes one whole turn
  (379 deg at its furthest, and it ends one turn from its start), and θ_2 is first within 2 deg at 0.69 s where no parameter
  off gives 0.52 s. The share of the energy on which the prediction rested did not tell this.
- Prediction 3, the friction in both system models: **confirmed.** The arm's furthest angle is 83 deg and θ_2 is within 2 deg
  at 0.56 s, with no approach that falls back. So the arm does not turn because the friction is high. It turns when the
  friction of the plant is higher than the friction in the system model: by 10 % or more, in the steps of prediction 1.
- Prediction 4, in the NMPC's system model alone: **confirmed.** 83 deg and 0.56 s, the same as with both.
- Prediction 5, in the EKF's system model alone: **confirmed.** Four turns and 2.84 s: the same as with neither model changed,
  to 3 deg and 0.01 s; the time from which θ_2 stays within 2 deg is 0.07 s later. So the friction in the NMPC's system model
  decides, and the friction in the EKF's makes no difference here.
- Prediction 6, the friction times 1.1 for 30 s: **confirmed.** θ_2 is never within 2 deg. 51 approaches fall back, one every
  0.586 s on average (0.565 to 0.595 s), the nearest 19.1 deg from the unstable equilibrium, and the arm ends 82 turns from
  its start.
- What the charts show, with the friction times 1.1, 1.15 and 1.2 ("Upright error", "Arm angle θ", "Motor torque u"): one
  motion, again and again.
  - The pendulum comes towards the unstable equilibrium and stops short of it: 20 to 28 deg short with 1.1, 23 to 36 deg with
    1.15, 28 to 44 deg with 1.2. Then it goes back to within 8 to 12 deg of the stable equilibrium, and comes again, every 0.57
    to 0.58 s on average.
  - At the instant at which it stops, the motor torque is at its negative limit of -50 mN m, and the arm turns at 14 to 17
    rad/s (from the second approach on).
  - The arm turns one way, at 15.7 to 18.5 rad/s on average in every second after the first: about 2.5 turns a second.
  - The motor torque is at one of its two limits in 96 to 98 % of every second: at the negative one in 59 to 77 % of the
    second, at the positive one in the rest.
  - The disturbance at 5 s does not end the motion. With 1.1 the approach after it stops 28 deg short and the next one 20 deg,
    and from there it is as before.
- What the charts show with 1.25, with 1.3 and with the arm's joint alone: approaches of the same kind, which stop 39 to 53 deg
  short, two, four and three of them. The next approach reaches the unstable equilibrium, and the arm ends 3 or 4 whole turns
  from its start.
- With the pendulum's joint alone no approach falls back; the arm goes round once during the swing-up.
- Measured beside it, and not an explanation:
  - *The EKF's estimate* stays near the true state, in the first repeat of every condition: the two angles within
    0.28 deg, the angular velocity of the arm θ̇_1 within 0.48 rad/s and of the pendulum θ̇_2 within 0.60 rad/s. Its RMS
    error of θ̇_1 is 0.03 rad/s with no parameter off, 0.09 to 0.17 rad/s in the three plants that are not stabilized, and
    0.13 rad/s with the friction times 1.3.
    With the plant's friction in the EKF's system model alone it is 0.02 rad/s, the smallest of all, and the arm turns four
    times. With it in the NMPC's alone it is 0.05 rad/s, and the arm does not turn.
  - *The arm's largest speed* is 13.7 rad/s with no parameter off and 19.1 rad/s with the friction times 1.05, where the arm's
    furthest angle is still 92 deg. It is 29 to 32 rad/s wherever the arm turns more than one whole turn.
  - *IPOPT's Newton iterations for one OCP* are 2.6 to 3.0 on average where the arm makes no whole turn, and 6.8 to 7.3 in
    the three plants that are not stabilized (at most 114).
  - *A motion of the same kind is on record with a right system model:* with the input within ±20 mN m the NMPC with IPOPT
    keeps the arm turning and never swings the pendulum up (the entry of 2026-12-26, case 15; the pendulum's issue #47).
    Whether the two are the same thing was not measured.

**Checks.**
- A case with a known answer: in the nine conditions in which the pendulum is stabilized, the largest angle after the
  disturbance is 2.50 to 2.59 deg, and the entries of 2026-12-23 have 2.5 to 2.6 deg with no parameter off.
- The two ways of making a record in the running program, each held against a record made the other way: with the friction in
  the system model times 1.0, the states are those of the record of the pendulum's own command, bit for bit; with the NMPC's
  and the EKF's functions each given the friction times 1.3, the states are those of the record with both changed at once,
  bit for bit. The log names the friction with which each of the two was built.
- The integration step of the simulated plant and of the EKF halved (8 RK4 steps per ms for 4), in one closed-loop simulation
  of each of the ten conditions made here and in the one of 30 s; the two conditions of the entry before this one were halved
  there. The time at which θ_2 is first within 2 deg moves by at most 0.001 s. The time from which it stays within 2 deg moves
  by at most 0.018 s (the friction in the EKF's system model alone). The arm's furthest angle moves by at most 2 deg where the
  pendulum is stabilized, and by at most 40 deg in 7000 where it is not (the friction times 1.2). Stabilized or not, and the
  count of approaches that fall back, are the same in all eleven; so is the number of whole turns at which the arm ends where
  the pendulum is stabilized. In the 30 s the nearest approach moves from 19.1 to 19.7 deg.
- The solver converged at every OCP of all 33 records and of the 11 with the integration step halved: none has a failed
  check. The residual of the energy balance is at most 2e-10 J in the 33.
- The floor over the three repeats: where the pendulum is stabilized, the two times are equal to 0.002 s and to 0.009 s, and
  the arm's furthest angle to 2 deg. Where it is not, the arm's furthest angle has a range of 32 to 46 deg in 7000.

**Not known.**
- Why a friction 10 to 20 % above the friction in the NMPC's system model leaves the closed loop in that motion, and one 25 or
  30 % above lets it out after two to four approaches. Not measured. The experiment that would tell: keep the NMPC's solution
  of every OCP during the motion, and hold the angle of the pendulum that it predicts beside the angle that the plant reaches.
- Whether the motion needs the wrong friction to go on, or is the NMPC's own: the closed loop with a right system model,
  started from a state of the motion, would tell.
- Whether the terminal cost (beta = 1, the default of today) or a prediction horizon longer than 0.5 s removes it. The maths
  page has: with beta = 0, stability rests on the horizon alone being long enough [26]. The horizon of 0.5 s is about the
  length of the swing-up with no parameter off, 0.52 s.
- Where the two boundaries are, between 1.05 and 1.1 and between 1.2 and 1.25 times.
- Why 30 % more friction in the pendulum's joint alone, which takes 6 % of the energy that friction takes, gives a whole turn.
- The same with the friction of the plant below the model's in steps (with 0.7 times the arm does not turn, in the entry
  before this one); with "Estimate length factor" on; with the real-time iteration in place of IPOPT; from another start.

**Scripts.** `studies/arm-turns-2026-12-31/`, beside this file in project-notes, with a README that names each file: `make.py`
makes the 33 (`make.log`, `make2.log`), `table.py` prints the numbers of the table and holds the two controls against their
records (`table.log`, `table.json`), `describe.py` prints what the charts are said to show and the measurements beside them
(`describe.log`), `halve.py` is the check with the integration step halved (`halve.log`), and `figure.py` draws
`arm-turns.png` from `table.json`.

## 2027-01-01: the terminal cost and a longer prediction horizon, with the friction of the simulated plant above the friction in the system model

**Question.** The entry before this one: with the weight of the terminal cost beta = 0 and a prediction horizon of 0.5 s, the
pendulum is never stabilized when the friction of the simulated plant is 10 to 20 % above the friction in the NMPC's system
model. It left as not known whether the terminal cost or a longer prediction horizon removes that motion. Two questions here,
each answered by one number: in how many closed-loop simulations of three the pendulum is stabilized within the 8 s, with the
friction of both joints of the simulated plant 1.1, 1.2 and 1.3 times its default.
1. With beta = 1, the default of today, and the prediction horizon of 0.5 s.
2. With beta = 0 and a prediction horizon of 1 s.

Beside that number, as in the entry before this one: the arm's furthest angle from its start, and the time at which the angle
of the pendulum θ_2 is first within 2 deg of the unstable equilibrium.

**Conditions.** As the entry before this one: the NMPC with IPOPT under output feedback, "Estimate length factor" off, every
other setting at its default; from the stable equilibrium at rest, 8 s, a disturbance of 5 mN m lasting 0.02 s at 5 s; three
repeats of each condition (θ_2 at the start moved by 0, 1e-6 and 2e-6 rad).
- *The NMPC's settings, three pairs:* beta = 0 with a prediction horizon of 0.5 s (N = 100; the records of the two entries
  before this one, not made again); beta = 1 with 0.5 s, both at their default; beta = 0 with 1 s (N = 200). The sampling time
  of the NMPC stays 5 ms.
- *The friction of the simulated plant times f:* as in the entry before this one, for f = 1.0, 1.1, 1.2 and 1.3. The friction
  in the system model stays as it is.
- *The code:* the pendulum's branch `ekf-against-the-maths-page` at `eb84e2a`, not dirty, RunLab 1.31.0, this laptop. 24
  closed-loop simulations made here, one at a time: the 18 that had been offered, and 6 with no parameter off, said with the
  predictions. 8 more for the check with the integration step halved. Every setting changed is on the "New run" form, so the
  24 records are in the pendulum's `results/simulation/` and in the Lab.
- *The laptop's memory:* before the 12 with the horizon of 1 s, one closed-loop simulation of 0.05 s built the solver for that
  horizon. The largest resident memory of a process was 158 MB then, and 174 MB over the 12. No memory cap was set.
- *Stabilized*, *an approach that falls back* and *the floor*: as in the entry before this one.

**Predictions, said in the chat before the first closed-loop simulation.**
1. *beta = 1, horizon 0.5 s, the friction times 1.1, 1.2 and 1.3:* stabilized in 9 of 9. Wrong if any of the nine is not.
2. *beta = 0, horizon 1 s, the same frictions:* stabilized in 9 of 9. Wrong if any of the nine is not. Source of 1 and 2: the
   maths page, section 10: "With β = 0 stability rests on the horizon alone being long enough [26]". Said beside it: the
   terminal cost is the only term of the cost that weighs the angular velocity of the arm θ̇_1, and a horizon of 1 s covers
   almost two periods of the motion that does not end.
3. *Both pairs with no parameter off:* stabilized, no whole turn of the arm, θ_2 within 2 deg before 1 s. The source named in
   the chat for beta = 1 was a record of 2026-12-26 with 0.49 s. That is another number, the time from which θ_2 stays within
   10 deg. The entry that has this one is the first of 2026-12-25 on the terminal cost: within 2 deg for good from 0.904 to
   0.911 s. For the horizon of 1 s there was no record.

No prediction for how many turns the arm makes, nor for how late the pendulum is stabilized.

**The results.** A range is over the three repeats.

| the NMPC's settings | friction of the simulated plant | stabilized | θ_2 first within 2 deg of the unstable equilibrium [s] | θ_2 within 2 deg for good [s] | the arm's furthest angle from its start [deg] | the arm at the end [turns from its start] | approaches that fall back | share of the first 3 s with the motor torque at a limit |
|---|---|---|---|---|---|---|---|---|
| beta = 0, horizon 0.5 s | times 1.0 | 3 of 3 | 0.52 | 0.96 | 91 | 0 | 0 | 0.16 |
| beta = 0, horizon 0.5 s | times 1.1 | 0 of 3 | never | never | 7436 to 7468 | 20.7, still turning | 13 | 0.97 to 0.98 |
| beta = 0, horizon 0.5 s | times 1.2 | 0 of 3 | never | never | 7014 to 7060 | 19.5 to 19.6, still turning | 14 | 0.98 |
| beta = 0, horizon 0.5 s | times 1.3 | 3 of 3 | 2.84 | 3.36 to 3.37 | 1466 to 1468 | 4 | 4 | 0.89 to 0.90 |
| beta = 1, horizon 0.5 s | times 1.0 | 3 of 3 | 0.51 | 0.91 | 89 | 0 | 0 | 0.15 |
| beta = 1, horizon 0.5 s | times 1.1 | 3 of 3 | 0.57 | 0.90 | 91 | 0 | 0 | 0.22 |
| beta = 1, horizon 0.5 s | times 1.2 | 3 of 3 | 0.85 | 1.28 | 86 | 0 | 1 | 0.27 |
| beta = 1, horizon 0.5 s | times 1.3 | 3 of 3 | 1.31 to 1.32 | 1.31 to 1.32 | 152 | 0 | 1 | 0.23 |
| beta = 0, horizon 1 s | times 1.0 | 3 of 3 | 0.51 | 0.91 | 89 | 0 | 0 | 0.15 |
| beta = 0, horizon 1 s | times 1.1 | 3 of 3 | 0.57 | 0.90 twice, 1.30 once | 90 | 0 | 0 | 0.23 |
| beta = 0, horizon 1 s | times 1.2 | 0 of 3: IPOPT does not converge at the OCP at t = 0.240 s, and the closed-loop simulation ends there | | | | | | |
| beta = 0, horizon 1 s | times 1.3 | 0 of 3: IPOPT does not converge at the OCP at t = 0.225 s, and the closed-loop simulation ends there | | | | | | |

The figure of the two numbers, every repeat its own mark, is `terminal-cost-and-horizon.png` in the study folder named under
"Scripts".

- Prediction 1, beta = 1: **confirmed.** The pendulum is stabilized in 9 of 9, and the arm makes no whole turn: its furthest
  angle is 86 to 152 deg, where beta = 0 gives 1466 to 7468 deg. θ_2 is first within 2 deg at 0.57, 0.85 and 1.31 s, where
  beta = 0 gives never, never and 2.84 s.
- Prediction 2, the horizon of 1 s: **refuted.** The pendulum is stabilized in 3 of 9.
  - With the friction times 1.1: in 3 of 3, with no whole turn of the arm, and with the numbers of beta = 1 to 0.003 s and
    1 deg, but for the one time named under "What the charts show".
  - With 1.2 and 1.3: IPOPT does not converge at one OCP (`Infeasible_Problem_Detected`), at 0.240 s and at 0.225 s. That is
    before the first approach of the pendulum. By the project's rule the controller gives no input from there, and the
    closed-loop simulation ends, is saved, and counts its failed check.
  - So for 1.2 and 1.3 the question whether the longer horizon removes the motion is **not answered**: the six records end
    before the motion could begin. What they show is a property of the solver, not of the OCP's solution.
- Prediction 3, no parameter off: **confirmed** for both pairs. The arm's furthest angle is 89 deg, and θ_2 is first within
  2 deg at 0.51 s. The two pairs give the same numbers there, to 0.003 s and 0.1 deg.
- What the charts show ("Upright error", "Arm angle θ", "Motor torque u", and "Iterations" and "Messages" under Solver):
  - *beta = 1, the friction times 1.1:* θ_2 is within 2 deg at 0.570 s, leaves the 2 deg again by at most 25 deg, and is back
    within them from 0.90 s. With no parameter off it does the same by at most 6.5 deg, from 0.525 to 0.910 s.
  - *beta = 1, times 1.2:* one approach falls back, at 0.50 s, 38 deg short of the unstable equilibrium. The next one reaches
    it at 0.85 s. θ_2 is outside the 2 deg once more, by at most 4.8 deg, until 1.28 s.
  - *beta = 1, times 1.3:* one approach falls back, at 0.39 s, 62 deg short. The next one reaches the unstable equilibrium at
    1.31 s, and θ_2 stays within 2 deg.
  - *beta = 1, all four:* the motor torque is at one of its limits in 47, 67, 80 and 69 % of the first second (the friction
    times 1.0 to 1.3), and never in the second and the third second. The arm's largest speed is 13 to 19 rad/s, where
    beta = 0 gives 29 to 32 rad/s with the three frictions above the model's.
  - *beta = 0, horizon 1 s, times 1.0 and 1.1:* as beta = 1 with 0.5 s. In one repeat of three with 1.1, θ_2 is within 2 deg
    for good only from 1.30 s. Near 1.3 s θ_2 comes to 1.95, 1.96 and 2.03 deg from the unstable equilibrium in the three
    repeats: the 2 deg are passed by 0.03 deg in one of them and not in the two others.
  - *beta = 0, horizon 1 s, times 1.2 and 1.3:* the records end at 0.240 s and at 0.225 s, and in them θ_2 is never nearer
    than 137 deg to the unstable equilibrium. At 0.200 s the four closed loops with the horizon of 1 s are within 1.6 deg of
    each other in the angle of the arm θ_1, within 1.1 deg in θ_2 and within 0.6 rad/s in the two angular velocities, and
    the motor torque has been at one of its limits in 97 % of the 0.2 s in all four.
- Measured beside it, and not an explanation:
  - *IPOPT's Newton iterations at the OCPs from 0.220 s to 0.260 s,* the largest count of each condition (the first repeat;
    3000 are allowed):

    | the NMPC's settings | times 1.0 | times 1.1 | times 1.2 | times 1.3 |
    |---|---|---|---|---|
    | beta = 0, horizon 0.5 s | 9 | 61, at 0.260 s | 114, at 0.225 s | 15 |
    | beta = 1, horizon 0.5 s | 13 | 63, at 0.250 s | 1080, at 0.240 s | 475, at 0.225 s |
    | beta = 0, horizon 1 s | 7 | 77, at 0.250 s | 509, at 0.240 s: does not converge | 395, at 0.220 s; 151, at 0.225 s: does not converge |

    With beta = 1 the OCP at the same instant converges, after 1080 and 475 Newton iterations: the largest counts of those
    records. On average an OCP takes 2.7 to 3.8 Newton iterations with beta = 1, and 2.8 to 3.1 with the horizon of 1 s where
    the simulation goes through.
  - *The exit is the one of the pendulum's issue #20,* which is open, and of case B of the entry of 2026-12-24 (the
    pendulum's rod 30 % longer than in the system model): there IPOPT's restoration phase ended at a stationary point of
    the constraint violation, and a solution existed. Here that was not looked at. What holds by the statement of the OCP
    (`nmpc.problem`): these settings have no limit on an angle and no terminal constraint, so repeating the input before
    meets every constraint, and each of these OCPs has a point that meets its constraints. IPOPT's message says where IPOPT
    stopped, not that the OCP has no solution.
  - *The largest angle after the disturbance* is 2.76 to 2.85 deg with beta = 1 and 2.75 to 2.79 deg with the horizon of
    1 s, where beta = 0 with 0.5 s gives 2.50 to 2.59 deg.
  - *The mean CPU time of one OCP* is 7.3 to 9.5 ms with beta = 1 and the horizon of 0.5 s, and 12.9 to 14.1 ms with the
    horizon of 1 s where the simulation goes through; on this laptop, with other programs running.

**Checks.**
- A case with a known answer, beta = 1 with no parameter off: θ_2 is within 2 deg for good from 0.911 to 0.913 s, and its
  largest angle after the disturbance is 2.76 to 2.81 deg. The two entries of 2026-12-25 on the terminal cost have 0.904 to
  0.911 s and 2.78 to 2.81 deg, with three starts 0.2 deg apart. For the horizon of 1 s no earlier record exists.
- The integration step of the simulated plant and of the EKF halved (8 RK4 steps per ms for 4), in the first repeat of each
  of the eight conditions made here. Stabilized or not, the count of approaches that fall back, the arm's furthest angle (to
  1 deg) and the time at which θ_2 is first within 2 deg (to 0.001 s) are the same in all eight. The time from which θ_2
  stays within 2 deg moves by at most 0.001 s, but with the horizon of 1 s and the friction times 1.1: there it moves from
  0.904 to 1.306 s, by the same 0.03 deg at 1.3 s as in the third repeat. The largest angle after the disturbance moves by
  up to 0.08 deg. With the horizon of 1 s and the friction times 1.2 and 1.3, IPOPT stops at the same two OCPs.
- The solver: no failed check in the 12 records with beta = 1, nor in the 6 with the horizon of 1 s and the friction times
  1.0 and 1.1. Two failed checks in each of the 6 with 1.2 and 1.3: the OCP at which IPOPT does not converge, and the state
  that is not finite one integration step later. The residual of the energy balance is at most 5e-11 J in the 36 records of
  the table.
- The floor over the three repeats: the two times are equal to 0.004 s and the arm's furthest angle to 1 deg, but for the
  one time named above. With the horizon of 1 s the three repeats stop at the same OCP: a shift of 1e-6 rad does not act as
  a new sample there (as in the entry of 2026-12-24), so for the stop the three count as one.

**Not known.**
- Whether a prediction horizon of 1 s removes the motion with the friction times 1.2 and 1.3: IPOPT stops first. The
  experiment that would tell: the OCP at 0.240 s solved again from another initial guess, and the closed loop continued
  from there. The entry of 2026-12-24 tried four other ways of starting IPOPT in closed loop; in its case with a wrong
  model parameter (case B) none of them went through its 1.5 s.
- Why the OCPs near 0.23 s take IPOPT so many Newton iterations when the friction of the plant is 20 or 30 % above the
  model's, in each of the three pairs of settings. Not measured.
- Which part of the terminal cost removes the motion. Its weight on the angular velocity of the arm θ̇_1 was said with the
  prediction and not tested: a weight on θ̇_1 in the stage cost, 0 by default, with beta = 0 would tell.
- beta = 1 from another start: the pendulum's issue #37, which is open, has the NMPC with beta = 1 not starting with the
  pendulum at rest from 105 to 148 deg, with no parameter off. Here the start is the stable equilibrium only.
- The frictions between (1.05, 1.15, 1.25 times), one joint alone, and a friction below the model's; a horizon between 0.5 s
  and 1 s; beta = 1 with the horizon of 1 s; the real-time iteration in place of IPOPT; "Estimate length factor" on (the
  two sets of 21 of 2026-12-31 on the length factor have beta = 0).

**Scripts.** `studies/terminal-cost-and-horizon-2027-01-01/`, beside this file in project-notes, with a README that names
each file: `make.py` makes the 24 and the one of 0.05 s (three logs), `table.py` prints the numbers of the table
(`table.log`, `table.json`), `describe.py` prints what the charts are said to show and the measurements beside them
(`describe.log`), `halve.py` is the check with the integration step halved (`halve.log`), and `figure.py` draws
`terminal-cost-and-horizon.png` from `table.json`.

## 2027-01-01: the two results of 2026-12-31 on the length factor, again with the weight of the terminal cost beta = 1

**Question.** The two entries of 2026-12-31 on the length factor, "the estimated length factor when another model parameter is
wrong, with the NMPC" and "what predicting with the estimated length factor changes for the NMPC", were made with the weight of
the terminal cost beta = 0. With beta = 0 the arm turns whole turns when the friction of the simulated plant is above the
model's, and the pendulum is never stabilized with the mass times 1.3. Do the two results hold with beta = 1, the default? The
same numbers as there, for each of the seven simulated plants, with "Estimate length factor" on and off: whether the pendulum is
stabilized; the EKF's estimate s of the factor on the pendulum's length at 8 s; the time from which the angle of the pendulum
θ_2 stays within 2 deg of the unstable equilibrium; the largest angle of θ_2 from the unstable equilibrium after the
disturbance; the arm's furthest angle from its start; the RMS estimation error of the angular velocity of the pendulum θ̇_2 in
the first second.

**Conditions.** As those two entries, with beta = 1: the NMPC with IPOPT under output feedback, every other setting at its
default (the prediction horizon is 0.5 s); "Estimate length factor" on at its defaults (initial standard deviation 0.3, not
updated within 20 deg of the unstable equilibrium) or off; from the stable equilibrium at rest, 8 s, a disturbance of 5 mN m
lasting 0.02 s at 5 s. In every simulated plant the pendulum's length is right, so s should be 1.
- *The simulated plants:* the factor on the motor torque, the pendulum's mass, or the friction (the viscous, Coulomb and
  breakaway torques of both joints together), times 0.7 or times 1.3; and the plant with no parameter off.
- *Repeats:* three for each plant and each set, θ_2 at the start moved by 0, 1e-6 and 2e-6 rad. 42 closed-loop simulations, one
  at a time, saved in the pendulum's `results/simulation/` as `mismatch-beta1-nmpc-<plant>-alpha0-<the shift in deg>` (on) and
  `mismatch-beta1-lengthoff-nmpc-<plant>-alpha0-<the shift in deg>` (off). 14 more for the check with the integration step
  halved.
- *The code:* the pendulum's branch `ekf-against-the-maths-page` at `eb84e2a`, not dirty, RunLab 1.31.0, this laptop. No process
  took more than 176 MB, and no memory cap was set.
- *The control:* six of the 42 have the settings of six records of the entry before this one (the estimate off, with no
  parameter off and with the friction times 1.3). They were made again on purpose.
- *Stabilized* and *an approach that falls back:* as in the entries before this one.
- *The floor* of a difference between on and off: the larger of the two ranges over the three repeats, and beside it what the
  number moves when the integration step is halved (under "Checks").

**Predictions, said in the chat before the first closed-loop simulation.**
1. *Stabilized:* in 3 of 3, on and off, in the six plants other than the mass times 1.3. Wrong if any of the 36 is not. From the
   records of 2026-12-31 with beta = 0, the entry before this one for the friction, and the entry of 2026-12-26 for the motor
   torque 20 % off.
2. *The friction times 1.3:* no whole turn of the arm, on or off. Wrong if the arm passes 360 deg in any of the six. From the
   entry before this one, which has it with the estimate off.
3. *s at 8 s:* more than 0.10 from 1 with the mass off; within 0.05 of 1 with the friction off; within 0.01 with no parameter
   off. Wrong if any of the five is outside. From the records of 2026-12-23 and 2026-12-31, which agree.
4. *The mass times 0.7:* the largest angle after the disturbance is larger with the estimate on. Wrong if the difference is
   inside the floor or the other way. From the entry of 2026-12-31: 0.7 deg larger.
5. *The RMS estimation error of θ̇_2 in the first second:* smaller with the estimate off in the four plants with the motor
   torque or the mass off. Wrong if it is not smaller in any of the four. From the entry of 2026-12-31: a quarter to a half
   smaller.

No prediction, so exploration: the mass times 1.3, never stabilized with beta = 0; s with the motor torque off; the time from
which θ_2 stays within 2 deg, on against off.

**The results.** In a cell with two values: "Estimate length factor" on, then off. A range is over the three repeats.

| simulated plant | stabilized | s at 8 s | θ_2 within 2 deg of the unstable equilibrium for good [s] | largest angle of θ_2 from the unstable equilibrium after the disturbance [deg] | the arm's furthest angle from its start [deg] | approaches that fall back | RMS estimation error of θ̇_2, first second [deg/s] |
|---|---|---|---|---|---|---|---|
| no parameter off | 3 of 3, 3 of 3 | 1.001 | 0.90, 0.91 | 2.75 to 2.83, 2.76 to 2.81 | 88, 89 | 0, 0 | 2.4 to 2.5, 2.1 |
| motor torque times 0.7 | 3 of 3, 3 of 3 | 1.075 | 1.35, 1.18 | 3.26 to 3.37, 3.56 to 3.76 | 92, 85 | 2, 1 | 14.7, 12.9 |
| motor torque times 1.3 | 3 of 3, 3 of 3 | 0.952 | 0.66 to 0.67, 0.62 to 0.63 | 2.66 to 2.69, 2.50 to 2.53 | 56, 72 | 0, 0 | 12.0, 9.0 to 9.1 |
| mass times 0.7 | 3 of 3, 3 of 3 | 0.868 | 1.07 to 1.09, 0.61 | 4.61 to 4.69, 3.84 to 3.93 | 88, 75 | 0, 0 | 6.5 to 6.6, 4.1 to 4.2 |
| mass times 1.3 | 3 of 3, 3 of 3 | 1.112 | 1.43 (2.03 with the integration step halved), 1.30 | 1.89 to 1.97, 2.29 to 2.30 | 143, 163 | 1 (2 with the integration step halved), 1 | 8.0, 5.2 |
| friction times 0.7 | 3 of 3, 3 of 3 | 0.972 | 0.65, 0.67 | 2.94 to 3.00, 2.76 to 2.86 | 79, 76 | 0, 0 | 3.3, 2.9 to 3.0 |
| friction times 1.3 | 3 of 3, 3 of 3 | 1.016 | 1.35 to 1.36, 1.31 to 1.32 | 2.68 to 2.79, 2.79 to 2.83 | 84, 152 | 1, 1 | 3.4, 3.2 |

(The filter's own standard deviation of s at 8 s is 0.0017 to 0.0026.)

The figure of the third, fourth and fifth numbers is `on-and-off-beta1.png` in the study folder named under "Scripts": a filled
mark for each of the 42, and a ring for each first repeat made again with the integration step halved.

- Prediction 1, stabilized: **confirmed.** 36 of 36.
- Prediction 2, the arm with the friction times 1.3: **confirmed.** Its furthest angle is 84 deg with the estimate on and 152
  deg with it off, where beta = 0 gave 1103 deg and 1466 to 1468 deg.
- Prediction 3, s at 8 s: **confirmed** in the five. With the mass off s ends 13 % low and 11 % high; with the friction off 2.8
  % low and 1.6 % high; with no parameter off 0.1 % high.
- Prediction 4, the mass times 0.7: **confirmed.** The largest angle after the disturbance is 0.77 deg larger with the estimate
  on, a fifth more. The floor is 0.09 deg, and halving the integration step moves the two numbers by at most 0.07 deg.
- Prediction 5, the estimation error: **confirmed** in the four. It is smaller with the estimate off by 12 % (motor torque times
  0.7), 25 % (motor torque times 1.3), 37 % (mass times 0.7) and 35 % (mass times 1.3).
- No prediction was made for the rest. What was measured:
  - *The mass times 1.3:* stabilized in 3 of 3, on and off, where beta = 0 gave 0 of 3 twice. The arm makes no whole turn: 143
    and 163 deg at its furthest. One approach of the pendulum falls back, near 0.39 s and 62 to 66 deg short of the unstable
    equilibrium, and the next one reaches it. The time with the estimate on is not established: 1.43 s in the three repeats, and
    2.03 s in the closed-loop simulation with the integration step halved, where two approaches fall back (under "Checks").
  - *s with the motor torque off:* 1.075 (times 0.7) and 0.952 (times 1.3). With beta = 0 it was 0.975 and 0.922, and with the
    energy swing-up + PID 1.11 and 0.80 (2026-12-23). With the motor torque times 0.7, s ends on the other side of 1 than with
    beta = 0.
  - *The time from which θ_2 stays within 2 deg, on against off.* With the estimate on it is later in five of the six plants
    with a parameter off: by 0.04 s (motor torque times 1.3, friction times 1.3), by 0.17 s (motor torque times 0.7), by 0.47 s
    (mass times 0.7), and with the mass times 1.3 by 0.13 s, or by 0.73 s with the integration step halved. It is 0.03 s earlier
    with the friction times 0.7, and 0.01 s earlier with no parameter off. The floor is at most 0.023 s.
  - *The largest angle after the disturbance, in the other plants.* With the estimate on it is 0.16 deg larger with the motor
    torque times 1.3, 0.30 deg smaller with the motor torque times 0.7 (the floor there is 0.20 deg), and 0.37 deg smaller with
    the mass times 1.3. With no parameter off and with the friction off the difference is **undecided**: it is at most 0.16 deg,
    where the range over the repeats is up to 0.11 deg and halving the integration step moves the number by up to 0.15 deg.
- Held beside the two entries with beta = 0:
  - *The estimate.* s at 8 s is within 0.003 of its value with beta = 0 in three plants (no parameter off, mass times 0.7,
    friction times 0.7), 0.01 to 0.03 from it in three (friction times 1.3, mass times 1.3, motor torque times 1.3), and 0.10
    higher with the motor torque times 0.7. It ends up to 13 % wrong with the mass off and up to 7.5 % with the motor torque
    off, where beta = 0 gave 13 % and 8 %.
  - *Stabilized:* in the same plants on and off, as with beta = 0. With beta = 1 that is all seven.
  - *The delay with the estimate on.* With beta = 0 the time from which θ_2 stays within 2 deg was 0.4 to 0.5 s later in three
    plants (motor torque times 0.7, mass times 0.7, friction times 0.7). With beta = 1 it is 0.17 s and 0.47 s later in the
    first two, and not later with the friction times 0.7.
  - *The friction times 1.3:* with beta = 0 the estimate brought that time forward by 1.2 s, with three turns of the arm against
    four. With beta = 1 the arm does not turn, and the two times are 0.04 s apart.
  - *The largest angle after the disturbance with the mass times 0.7:* 0.73 deg larger with the estimate on with beta = 0, and
    0.77 deg with beta = 1.
- What the charts show ("Upright error" and "Arm angle θ" under Outputs, "Length factor" under Estimation):
  - *All 14 conditions:* θ_2 is within 2 deg of the unstable equilibrium for good by 1.43 s. The arm goes 56 to 163 deg from its
    start during the swing-up, is within 1.4 deg of its start from 2 s to the disturbance, and moves 6 to 12 deg after the
    disturbance.
  - *An approach that falls back* is in three plants only, on and off: the motor torque times 0.7, the mass times 1.3 and the
    friction times 1.3. In each of the six conditions the pendulum comes within 46 to 85 deg of the unstable equilibrium between
    0.38 and 0.47 s and falls back, and the next approach reaches it. With the motor torque times 0.7 and the estimate on, the
    count is 2: the first swing, at 0.16 s and 137 deg from the unstable equilibrium, is also an approach that falls back by its
    definition.
  - *Between the first time within 2 deg and the time for good,* θ_2 is outside the 2 deg again while the arm comes back to its
    start. With no parameter off it is outside by at most 5.5 deg (on) and 6.5 deg (off), from 0.53 s to 0.90 s and to 0.91 s.
    With the mass times 0.7 and the estimate on it is outside twice, by at most 2.7 deg, until 1.07 s; with the estimate off it
    stays within 2 deg from the first time, 0.61 s.
  - *"Length factor":* s moves during the swing-up, between 0.68 and 1.39 over the seven plants, and is constant from the
    sampling instant at which θ_2 first comes within 20 deg of the unstable equilibrium, at 0.40 to 0.78 s. It keeps the value
    it had at that instant.
- Measured beside it, and not an explanation:
  - *The largest angle after the disturbance, and s.* In the six conditions of the two weights in which the difference between
    on and off is above the floor and above what halving the integration step moves, the angle is larger with the estimate on
    where s is below 1, and smaller where s is above 1:

    | simulated plant, weight of the terminal cost | s at 8 s | largest angle after the disturbance, on minus off [deg] |
    |---|---|---|
    | mass times 0.7, beta = 0 | 0.865 | +0.73 |
    | mass times 0.7, beta = 1 | 0.868 | +0.77 |
    | motor torque times 1.3, beta = 0 | 0.922 | +0.19 |
    | motor torque times 1.3, beta = 1 | 0.952 | +0.16 |
    | motor torque times 0.7, beta = 1 | 1.075 | -0.30 |
    | mass times 1.3, beta = 1 | 1.112 | -0.37 |

    The entry of 2026-12-23 "the NMPC predicts with the learnt rod length" has the same direction with the length itself wrong:
    3.7 to 3.8 deg with a rod 30 % shorter and s = 0.70, and 1.9 deg with a rod 30 % longer and s = 1.30, against 2.5 to 2.6 deg
    with the rod right.
  - *IPOPT's Newton iterations.* An OCP takes 2.7 to 4.4 on average. In the three plants with an approach that falls back, the
    largest count of a record is at an OCP between 0.225 and 0.265 s: 340 and 158 (motor torque times 0.7, on and off), 815 and
    490 (mass times 1.3), 691 and 475 (friction times 1.3), of the 3000 allowed. In the other four plants it is 42, at the first
    OCP.

**Checks.**
- *The control:* the six records made here with the settings of six records of the entry before this one have the same states,
  inputs and estimates as those, bit for bit.
- *A case with a known answer,* beta = 1 with no parameter off and the estimate off: θ_2 is within 2 deg for good from 0.911 to
  0.913 s, and its largest angle after the disturbance is 2.76 to 2.81 deg. The two entries of 2026-12-25 on the terminal cost
  have 0.904 to 0.911 s and 2.78 to 2.81 deg. With the estimate on and no parameter off, s ends 0.1 % above 1; the entry of
  2026-12-31 has 0.1 % below 1 with beta = 0.
- *The integration step of the simulated plant and of the EKF halved* (8 RK4 steps per ms for 4), in the first repeat of each of
  the 14 conditions. Stabilized or not is the same in all 14.
  - *In 12 of the 14* the two records differ by at most 0.4 deg in θ_2 at any instant. s at 8 s is the same to four decimals,
    the arm's furthest angle to 1 deg, and the time at which θ_2 is first within 2 deg to 0.001 s. The time from which θ_2 stays
    within 2 deg moves by at most 0.003 s, and by 0.010 s with the mass times 0.7 and the estimate on, which is inside the range
    over the repeats there. The largest angle after the disturbance moves by up to 0.15 deg, and the estimation error by up to
    0.1 deg/s.
  - *The friction times 1.3, the estimate on:* the two records differ by up to 3.4 deg in θ_2. Near 0.85 s θ_2 comes to 1.94 deg
    from the unstable equilibrium in one and to 2.10 deg in the other, so it is first within 2 deg at 0.84 s in one and at 1.36
    s in the other. The time from which it stays within 2 deg moves by 0.001 s.
  - *The mass times 1.3, the estimate on:* the two records are two different motions. With the integration step halved, two
    approaches fall back and not one, and θ_2 is within 2 deg from 2.03 s and not from 1.43 s. What is the same in both:
    stabilized, the arm's furthest angle (143 deg), the largest angle after the disturbance (1.92 and 1.89 deg), and s at 8 s
    (1.1124 and 1.1130).
  - *Where those two records part.* Until the OCP at t = 0.250 s the two closed loops are in the same state: the two estimates
    differ by at most 2e-5 rad or rad/s. At that OCP IPOPT returns a solution of cost 123.6 after 815 Newton iterations in one
    record, and a solution of cost 168.6 after 234 in the other: two different local solutions of one OCP, from initial states
    that agree to 2e-5. From the OCP at 0.300 s the two inputs differ, -41.6 and +50.0 mN m, and the two motions with them.
  - *The same in two more conditions, with less at stake.* With the friction times 1.3 and the estimate on, the two inputs are
    -38.1 and -1.5 mN m at the OCP at 0.460 s, from estimates that agree to 2e-7. With the mass times 1.3 and the estimate off,
    they are 21.3 and 20.0 mN m at 0.300 s, from estimates that agree to 4e-8, and the two records then differ by at most 0.3
    deg. In the other 11 conditions no OCP gives two closed loops in the same state (to 1e-3) costs more than 1 % apart or
    inputs more than 1 mN m apart.
  - *What follows for the numbers.* With the mass times 1.3 and the estimate on, which local solution IPOPT returns at one OCP
    decides the time: a property of the solver, not of the system model. The three repeats there agree to 0.003 s, so a shift of
    1e-6 rad at the start does not act as a new sample (as in the entry before this one and in that of 2026-12-24), and the
    range over the repeats is not the spread of that time.
- *The solver:* no failed check in the 42 records, nor in the 14 with the integration step halved: IPOPT converged at every OCP.
  The residual of the energy balance is at most 2.4e-12 J in the 42.
- *The floor over the three repeats.* In the time from which θ_2 stays within 2 deg: 0.023 s (mass times 0.7, on), 0.010 s
  (motor torque times 1.3, on), and at most 0.005 s in the other twelve conditions. In the largest angle after the disturbance:
  0.20 deg (motor torque times 0.7, off), and at most 0.11 deg in the other thirteen. The arm's furthest angle is the same to 1
  deg, and s at 8 s to four decimals.

**Not known.**
- The time from which θ_2 stays within 2 deg with the mass times 1.3 and the estimate on: 1.43 s or 2.03 s, by the local
  solution that IPOPT returns at the OCP at 0.250 s. The experiment that would tell how often each comes: the same condition
  from starts further apart than 1e-6 rad.
- Why the estimate delays that time with the motor torque times 0.7 and with the mass off, as on 2026-12-31. Not measured.
- Whether the estimated length alone moves the largest angle after the disturbance, as its direction going with s would have it.
  The experiment that would tell: the plant with no parameter off, and the length in the NMPC's system model set by hand. That
  length is not a setting of the form.
- Why s with the motor torque times 0.7 is held at 1.075 here and at 0.975 with beta = 0. What is measured: s keeps the value of
  the instant at which θ_2 first comes within 20 deg, and in the 0.77 s before that instant it ranges from 0.70 to 1.39.
- What the estimate gains with beta = 1 when the pendulum's length is wrong, which is what it was made for. In all 84
  closed-loop simulations of the two weights the length is right. The entry of 2026-12-23 has the gain with beta = 0: a rod 30 %
  longer is stabilized in 3 of 3 with the estimate and in 0 of 3 with the nominal length.
- Why the OCPs near 0.23 s take IPOPT hundreds of Newton iterations in the three plants with an approach that falls back, and
  why one of them has two local solutions that IPOPT returns. The entry before this one has the same OCPs with the friction
  above the model's; the pendulum's issue #20 is open.
- beta = 1 from another start (the pendulum's issue #37); a model parameter off by another amount than 30 %; two parameters off
  at once; the real-time iteration in place of IPOPT.

**Scripts.** `studies/length-mismatch-beta1-2027-01-01/`, beside this file in project-notes, with a README that names each file:
`make.py` makes the 42 (`make.log`), `compare.py` holds them beside the 42 with beta = 0 and makes the control (`compare.log`,
`compare.json`), `describe.py` prints what the charts are said to show (`describe.log`), `halve.py` is the check with the
integration step halved (`halve.log`), `halved.py` finds where the two records of a condition part (`halved.log`,
`halved.json`), and `figure.py` draws `on-and-off-beta1.png` from the two jsons.

## 2027-01-01: what the estimated length factor gains for the NMPC when the pendulum's length is wrong, with the weight of the terminal cost beta = 1

**Question.** In the entry before this one the pendulum's length is right in every simulated plant, so the EKF's estimate s of
the factor on the pendulum's length had nothing to gain, and predicting with it cost. What does it gain when the length itself
is wrong? With the weight of the terminal cost beta = 1, for the pendulum 30 % shorter and 30 % longer than in the system model,
with "Estimate length factor" on and off: in how many closed-loop simulations of three the pendulum is stabilized; s at 8 s; the
time from which the angle of the pendulum θ_2 stays within 2 deg of the unstable equilibrium; the largest angle of θ_2 from the
unstable equilibrium after the disturbance; the arm's furthest angle from its start; the RMS estimation error of the angular
velocity of the pendulum θ̇_2 in the first second.

**Conditions.** As the entry before this one: the NMPC with IPOPT under output feedback, beta = 1, every other setting at its
default (the prediction horizon is 0.5 s); "Estimate length factor" on at its defaults (initial standard deviation 0.3, not
updated within 20 deg of the unstable equilibrium) or off; from the stable equilibrium at rest, 8 s, a disturbance of 5 mN m
lasting 0.02 s at 5 s.
- *The simulated plants:* the pendulum's length times 0.7 and times 1.3 at the same mass, with the form's "Pendulum length":
  0.0903 m and 0.1677 m for the system model's 0.129 m. Every other model parameter is right. The pendulum is a uniform rod in
  the simulated plant and in the system model, so the simulated plant with the length times 0.7 is the system model with s =
  0.7, but for the friction, which is Stribeck in the simulated plant only. The truth is inside the model here, apart from that
  friction.
- *On and off.* With the estimate on, the EKF's system model and the NMPC's both take the nominal length times s. With it off,
  both keep the nominal length. The form has no setting that changes one of the two alone.
- *Repeats:* three for each length and each set, θ_2 at the start moved by 0, 1e-6 and 2e-6 rad. 12 closed-loop simulations, one
  at a time, saved in the pendulum's `results/simulation/` as `lengthwrong-beta1-nmpc-length<factor>-alpha0-<the shift in deg>`
  (on) and `lengthwrong-beta1-lengthoff-nmpc-length<factor>-alpha0-<the shift in deg>` (off). 4 more for the check with the
  integration step halved.
- *The right length:* the six records of the entry before this one with no parameter off, not made again.
- *The code:* the pendulum's branch `ekf-against-the-maths-page` at `eb84e2a`, not dirty, RunLab 1.31.0, this laptop. No process
  took more than 175 MB, and no memory cap was set.
- *Stabilized* and *an approach that falls back:* as in the entries before this one.
- *The floor* of a difference between on and off: the larger of the two ranges over the three repeats, and beside it what the
  number moves when the integration step is halved (under "Checks").

**Predictions, said in the chat before the first closed-loop simulation.**
1. *The estimate on:* stabilized in 3 of 3, for both lengths. Wrong if any of the six is not. From the entry of 2026-12-23 "the
   NMPC predicts with the learnt rod length", which has 3 of 3 with beta = 0.
2. *s at 8 s:* within 0.01 of the true factor, 0.70 and 1.30. Wrong if outside. From the same entry: 0.696 to 0.697 and 1.297.
3. *The estimate off, the pendulum 30 % shorter:* stabilized in 3 of 3. Wrong if any of the three is not. From the same entry,
   whose table has the lean of the shorter rod with the code of that day, which predicted with the nominal length ("today 2.9"),
   and from the entry of 2026-12-26, where IPOPT goes through with the pendulum 15 % shorter and beta = 1.
4. *The estimate off, the pendulum 30 % longer:* stabilized in 3 of 3. Wrong if any of the three is not, or if IPOPT does not
   converge. Said with it: the basis is weak. With beta = 0 it was 0 of 3 (2026-12-23). The sources are for other conditions:
   the pendulum 15 % longer goes through with beta = 1 (2026-12-26), and beta = 1 stabilizes the mass times 1.3, which beta = 0
   never did (the entry before this one).
5. *The largest angle after the disturbance:* larger with the estimate on for the shorter pendulum, smaller with the estimate on
   for the longer one. Wrong if a difference is inside the floor or the other way. From the entry before this one, where that
   angle goes with s, and from 2026-12-23, which has the same direction.
6. *The RMS estimation error of θ̇_2 in the first second:* at least three times smaller with the estimate on, for both lengths.
   Wrong if it is not. From the entry of 2026-12-23 "the EKF learns the rod's length as a fifth state": 26.6 against 2.8 deg/s
   and 16.4 against 1.7 deg/s, with the energy swing-up + PID.

No prediction, so exploration: the time from which θ_2 stays within 2 deg, and the arm's furthest angle.

Not said with prediction 4, and seen when this entry was written: in the entry of 2026-12-23 the closed-loop simulations "with
the nominal length" had the EKF estimate s, and only the NMPC kept s = 1. Here, with the estimate off, neither the EKF nor the
NMPC has it.

**The results.** In a cell with two values: "Estimate length factor" on, then off. A range is over the three repeats.

| length of the pendulum of the simulated plant | stabilized | s at 8 s | θ_2 within 2 deg of the unstable equilibrium for good [s] | largest angle of θ_2 from the unstable equilibrium after the disturbance [deg] | the arm's furthest angle from its start [deg] | approaches that fall back | RMS estimation error of θ̇_2, first second [deg/s] |
|---|---|---|---|---|---|---|---|
| times 0.7 | 3 of 3, 3 of 3 | 0.7007 | 0.744 to 0.745, 1.501 to 1.504 | 4.07 to 4.21, 3.13 to 3.20 | 62, 106 | 0, 1 | 4.2, 29.8 |
| times 1, from the entry before this one | 3 of 3, 3 of 3 | 1.0010 | 0.901, 0.911 to 0.913 | 2.75 to 2.83, 2.76 to 2.81 | 88, 89 | 0, 0 | 2.4 to 2.5, 2.1 |
| times 1.3 | 3 of 3, 0 of 3 | 1.2999 to 1.3000 | 0.977 to 0.980, none: the three end at 0.645 s | 2.09 to 2.16, none | 105, 158 when the three end | 0, none counted: the three end while the pendulum falls back | 1.9 to 2.0, 19.4, both over the first 0.645 s |

(The filter's own standard deviation of s at 8 s is 0.0024 in all nine records with the estimate on.)

The figure of the third, fourth and last numbers is `on-and-off-length-wrong.png` in the study folder named under "Scripts": a
filled mark for each of the 18 closed-loop simulations that has the number, and a ring for the first repeat of each of the four
new conditions made again with the integration step halved.

- Prediction 1, the estimate on: **confirmed.** 6 of 6.
- Prediction 2, s at 8 s: **confirmed.** 0.7007 and 1.2999 to 1.3000: within 0.001 of the true factor.
- Prediction 3, the estimate off and the pendulum 30 % shorter: **confirmed.** 3 of 3.
- Prediction 4, the estimate off and the pendulum 30 % longer: **refuted.** 0 of 3. In the three, IPOPT does not converge at the
  OCP at t = 0.645 s, with the exit status "Infeasible_Problem_Detected" in the record, and the closed-loop simulation ends
  there. The entry of 2026-12-23 has 0 of 3 with beta = 0 too; there the EKF estimated s, and only the NMPC kept the nominal
  length.
- Prediction 5, the largest angle after the disturbance: **confirmed** for the shorter pendulum. It is 0.97 deg larger with the
  estimate on, a third more. The floor is 0.14 deg, and halving the integration step moves the two numbers by at most 0.03 deg.
  **Undecided** for the longer pendulum: with the estimate off the three closed-loop simulations end before the disturbance, so
  the 2.09 to 2.16 deg with the estimate on have no number to be held against.
- Prediction 6, the estimation error: **confirmed.** For the shorter pendulum it is seven times smaller with the estimate on.
  For the longer pendulum the three records with the estimate off cover 0.645 s of the first second; over that time it is ten
  times smaller with the estimate on.
- No prediction was made for the rest. What was measured:
  - *The time from which θ_2 stays within 2 deg.* For the shorter pendulum it is 0.74 s with the estimate on and 1.50 s with it
    off: half. For the longer pendulum it is 0.98 s with the estimate on. With the right length it is 0.90 and 0.91 s.
  - *The arm's furthest angle from its start.* For the shorter pendulum 62 deg with the estimate on and 106 deg with it off. For
    the longer pendulum 105 deg with the estimate on; with it off the arm is 158 deg from its start when the three end.
  - *After the disturbance, the shorter pendulum.* With the estimate on θ_2 stays within 2 deg again from 0.227 to 0.231 s after
    the start of the disturbance, and with it off from 0.264 to 0.272 s. So with the estimate on the largest angle is 0.97 deg
    larger and θ_2 is back 0.04 s earlier (the floor of the second is 0.008 s).
- Held beside the entry of 2026-12-23 "the NMPC predicts with the learnt rod length": beta = 0, from the stable equilibrium, a
  disturbance of 5 mN m at 5 s, and the code of that day, which did not yet hold s within 20 deg of the unstable equilibrium.
  - *Stabilized:* the same counts. With the estimate 3 of 3 for the three lengths. With the nominal length 0 of 3 for the longer
    pendulum, then as now because IPOPT does not converge at an OCP. Then the EKF estimated s and only the NMPC kept the nominal
    length; now neither has the estimate.
  - *The largest angle after the disturbance, with the estimate:* then 3.7 to 3.8, 2.5 to 2.6 and 1.9 deg for the three lengths,
    from the shortest; now 4.07 to 4.21, 2.75 to 2.83 and 2.09 to 2.16 deg. The same order, and each 0.2 to 0.4 deg larger now.
  - *The shorter pendulum leans more with the estimate than with the nominal length.* Then 3.7 to 3.8 deg against the 2.9 deg
    that its table gives for the code of that day ("today 2.9"), "Unexpected" and "Not explained" in that entry. Now 4.07 to
    4.21 deg against 3.13 to 3.20 deg. It is seen again, and it is still not explained.
  - *s at 8 s:* then 0.696 to 0.697, 0.996 to 0.997 and 1.297; now 0.7007, 1.0010 and 1.2999 to 1.3000.
- Held beside the entry before this one, where the length is right and another model parameter is 30 % off:
  - *What the estimate does for the NMPC.* There the pendulum is stabilized in the same plants with the estimate and without it,
    and with the estimate the time from which θ_2 stays within 2 deg is later in five of six plants. Here, for the shorter
    pendulum that time is half with the estimate, and for the longer pendulum the three closed-loop simulations with the
    estimate are stabilized and the three without it end at 0.645 s.
  - *The largest angle after the disturbance, and s.* The shorter pendulum adds a seventh row to the table there: s at 8 s is
    0.701, and the angle with the estimate on minus the angle with it off is +0.97 deg. The direction is that of the six rows:
    larger with the estimate where s is below 1. In the six rows s is a wrong factor; here it is the right one.
- What the charts show ("Upright error" and "Arm angle θ" under Outputs, "Length factor" under Estimation, "Iterations" and
  "Messages" under Solver), in the first repeat of each condition:
  - *The shorter pendulum, the estimate on:* one approach. θ_2 is first within 2 deg of the unstable equilibrium at 0.440 s, is
    outside again by at most 4.0 deg until 0.744 s, and stays within 2 deg from there. The arm goes 62 deg from its start and
    comes back.
  - *The shorter pendulum, the estimate off:* the first approach falls back at 0.346 s, 61.7 deg short of the unstable
    equilibrium. At the second, θ_2 is within 2 deg at 0.679 s. It is then outside twice, by at most 7.4 deg until 0.919 s and
    by at most 3.6 deg from 1.056 to 1.503 s. The arm goes 106 deg from its start.
  - *The longer pendulum, the estimate on:* one approach. θ_2 is first within 2 deg at 0.563 s, is outside again by at most 5.0
    deg until 0.979 s, and stays within 2 deg from there. The arm goes 105 deg from its start.
  - *The longer pendulum, the estimate off:* the pendulum comes to 8.5 deg from the unstable equilibrium at 0.548 s, where its
    angular velocity is zero, and falls back. At 0.644 s it is 27.4 deg from the unstable equilibrium and moves away from it at
    134 deg/s, and the arm is 158 deg from its start. Until then the motor torque is at one of its limits in 89 % of the
    sampling instants. IPOPT's Newton iterations at the last four OCPs are 9, 18, 65 and 989, and at the last, at 0.645 s, it
    does not converge.
  - *The arm outside the swing-up.* Between 2 s and the disturbance it is within 0.3 to 0.4 deg of its start with the estimate
    on, and within 1.8 deg with the estimate off and the shorter pendulum. After the disturbance it goes 11 and 12 deg from its
    start for the shorter pendulum, on and off, and 7 deg for the longer one.
  - *"Length factor":* s is within 5 % of the true factor for good from 0.018 s for the shorter pendulum and from 0.022 s for
    the longer one, and within 1 % from 0.055 s and from 0.108 s. It is constant from the sampling instant at which θ_2 first
    comes within 20 deg of the unstable equilibrium, at 0.40 s and at 0.51 s.
- Measured beside it, and not an explanation:
  - *IPOPT's Newton iterations.* With the estimate on an OCP takes 2.8 to 3.2 on average, and the largest count of a record is
    42, at the first OCP, as with the right length. With the estimate off and the shorter pendulum an OCP takes 4.1 on average;
    the largest count is 491, at the OCP at 0.285 s, before the approach that falls back at 0.346 s, and 10 OCPs of 1600 take
    more than 50. With the estimate off and the longer pendulum an OCP takes 15.7 on average over the 130 OCPs of a record.

**Checks.**
- *The length of the simulated plant did change.* Each of the 18 records holds the length that its condition says (`gain.py`
  stops if one does not). The EKF starts from s = 1 and is not given the length, and it ends within 0.001 of the factor set. The
  entry of 2026-12-23 on the fifth state threw a first set of closed-loop simulations away because its script had not changed
  the plant.
- *A case with a known answer:* the right length is the six records of the entry before this one, which holds them against the
  two entries of 2026-12-25 on the terminal cost. They were not made again.
- *The integration step of the simulated plant and of the EKF halved* (8 RK4 steps per ms for 4), in the first repeat of each of
  the four conditions. Stabilized or not is the same in the four.
  - *The three conditions in which the pendulum is stabilized:* the two records of a condition differ by at most 0.3 deg in θ_2
    at any instant. s at 8 s moves by 0.0001 at most, and the time at which θ_2 is first within 2 deg by 0.001 s at most. The
    time from which θ_2 stays within 2 deg moves by 0.002 s and 0.003 s with the estimate on, and by 0.008 s with the estimate
    off and the shorter pendulum. The largest angle after the disturbance moves by at most 0.03 deg, the arm's furthest angle by
    less than 1 deg, and the estimation error by less than 0.1 deg/s.
  - *The longer pendulum with the estimate off:* the two records differ by less than 0.05 deg in θ_2 over the time that both
    cover. With the integration step halved IPOPT converges at the OCP at 0.645 s, after 191 Newton iterations, and does not
    converge at the next one, at 0.650 s, after 114, with the same exit status. The stop is there with both integration steps,
    one OCP apart.
  - *Where the two records of a condition part.* In none of the four conditions is there an OCP at which two closed loops in the
    same state (the two estimates agree to 1e-3) get costs more than 1 % apart or inputs more than 1 mN m apart. The entry
    before this one has three conditions with such an OCP.
- *The solver:* no failed check in the nine of the 12 records in which the pendulum is stabilized, nor in the three of them made
  again with the integration step halved: IPOPT converged at every OCP. Each of the three records of the longer pendulum with
  the estimate off has two failed checks: the OCP at 0.645 s at which IPOPT does not converge, and the state that is not finite
  one integration step later. The second follows from the first: the controller gives no input from there. The residual of the
  energy balance is at most 2.1e-12 J in the 12.
- *The floor over the three repeats.* In the time from which θ_2 stays within 2 deg: 0.003 s at most. In the largest angle after
  the disturbance: 0.14 deg (the shorter pendulum, the estimate on), and 0.07 deg in the two other conditions that have the
  number. The arm's furthest angle is the same to 1 deg, and s at 8 s to four decimals.
- *The three repeats of the stop* agree in every digit that `describe.py` prints: the time of the stop, the nearest approach
  (8.48 deg at 0.548 s) and the four counts of Newton iterations. As in the entries before this one, a shift of 1e-6 rad at the
  start does not act as a new sample there: the 0 of 3 is one event, seen three times.

**Not known.**
- Whether the NMPC with the nominal length would stabilize the longer pendulum if IPOPT returned a solution at the OCP at which
  it stops. What is measured is the stop: IPOPT's exit status at 0.645 s, after the pendulum has fallen back from 8.5 deg. The
  experiment that would tell: that OCP given to IPOPT again from other initial guesses, and the closed loop continued from a
  solution, if there is one.
- Whether that stop is the one of the pendulum's issue #37. The issue has IPOPT end with the same exit status at the first OCP,
  with beta = 1 and not with beta = 0, from starts with the pendulum at rest 105 to 148 deg from the stable equilibrium. Here
  the pendulum is 153 deg from the stable equilibrium one millisecond before the OCP, and moves towards that range at 134 deg/s.
  The experiment that would tell: the same three closed-loop simulations with beta = 0 on today's code. The entry of 2026-12-23
  has 0 of 3 with beta = 0 on the code of that day, and does not say at which OCP.
- Which of its two uses carries the gain of the estimate. "Estimate length factor" changes the EKF's system model and the NMPC's
  at once: the estimation error of θ̇_2 is seven to ten times smaller, and the NMPC predicts with the right length. The entry of
  2026-12-23 has one of the two mixed cases, with beta = 0: the EKF estimates s, the NMPC keeps the nominal length, and the
  longer pendulum is stabilized in 0 of 3. With beta = 1 neither mixed case is measured. The experiment that would tell: the two
  mixed cases, with the length in the NMPC's system model set apart from the EKF's, which the form cannot state.
- Why the largest angle of the shorter pendulum after the disturbance is larger with the right length in the two system models
  than with the nominal length. Not measured; 2026-12-23 has it too.
- From which length on the NMPC with the nominal length stops. The entry of 2026-12-26 has IPOPT go through with the pendulum 15
  % longer and beta = 1, in another task: the reference of the arm steps to 45 deg at 4 s, and a disturbance of 20 mN m acts at
  7 s.
- The length wrong together with another model parameter; another start; the real-time iteration in place of IPOPT, which the
  entry of 2026-12-26 has stop at 0.310 s with the pendulum 15 % shorter and the estimate off.
- s over a longer time than 8 s with beta = 1. The entry of 2026-12-23 on the hold has its error at 40 s at 0.1 % at most, with
  beta = 0.

**Scripts.** `studies/length-wrong-beta1-2027-01-01/`, beside this file in project-notes, with a README that names each file:
`make.py` makes the 12 (`make.log`), `gain.py` holds them beside the six with the right length (`gain.log`, `gain.json`),
`describe.py` prints what the charts are said to show (`describe.log`), `halve.py` is the check with the integration step halved
(`halve.log`), `halved.py` finds where the two records of a condition part and prints their failed checks (`halved.log`,
`halved.json`), and `figure.py` draws `on-and-off-length-wrong.png` from the two jsons.

## 2027-01-01: which of its two uses carries the gain of the estimated length factor when the pendulum's length is wrong, with the weight of the terminal cost beta = 1

**Question.** In the entry before this one the pendulum of the simulated plant is 30 % shorter or 30 % longer than in the system
model, and "Estimate length factor" gains: the longer pendulum is stabilized only with it, and the shorter one stays within 2
deg of the unstable equilibrium in half the time. The setting switches two things at once: the EKF estimates the factor s on the
pendulum's length, and the NMPC predicts with that estimate. What does each of the two do alone? For both wrong lengths and the
weight of the terminal cost beta = 1, in two cases that the form cannot state:
- *the EKF alone:* the EKF estimates s, and the NMPC keeps the nominal length;
- *the NMPC alone:* the NMPC predicts with the true factor, and the EKF keeps the nominal length.

The numbers are those of the entry before this one: in how many closed-loop simulations of three the pendulum is stabilized; the
time from which the angle of the pendulum θ_2 stays within 2 deg of the unstable equilibrium; the largest angle of θ_2 from the
unstable equilibrium after the disturbance; the RMS estimation error of the angular velocity of the pendulum θ̇_2; s at the end
where the EKF estimates it. They are held beside the 12 records of that entry, which are the two other cases: *neither*
("Estimate length factor" off) and *both* (on).

**Conditions.** As the entry before this one: the NMPC with IPOPT under output feedback, beta = 1, every other setting at its
default (the prediction horizon is 0.5 s); from the stable equilibrium at rest, 8 s, a disturbance of 5 mN m lasting 0.02 s at 5
s; the pendulum's length of the simulated plant times 0.7 and times 1.3 at the same mass, every other model parameter right, and
the friction Stribeck in the simulated plant only.
- *The four cases:*

| case | the EKF's system model | the NMPC's system model over the prediction horizon | how it is made |
|---|---|---|---|
| neither | the nominal length | the nominal length | "Estimate length factor" off; the entry before this one |
| the EKF alone | the nominal length times its estimate s | the nominal length | "Estimate length factor" on at its defaults (initial standard deviation 0.3, not updated within 20 deg of the unstable equilibrium); in the running program the NMPC is built without the length factor and takes the four states of the estimate |
| the NMPC alone | the nominal length | the nominal length times the true factor, a constant, from the first OCP on | "Estimate length factor" off; in the running program the NMPC is built with the length factor and is handed the factor of the simulated plant |
| both | the nominal length times its estimate s | the nominal length times s, the EKF's estimate at each sampling instant | "Estimate length factor" on; the entry before this one |

- *"Both" is not the two mixed cases added.* In "both" the NMPC is handed the EKF's estimate, which starts at 1 and is within 1
  % of the true factor from 0.055 s for the shorter pendulum and from 0.108 s for the longer one (the entry before this one). In
  "the NMPC alone" it has the true factor from the first OCP. So "both" against "the NMPC alone" changes two things, and "both"
  against "the EKF alone" changes one.
- *The terminal cost* V_f is the cost to go of the LQR of the system model with the nominal length in all four cases: the maths
  page, section 10, has "With a learnt pendulum length they stay those of the nominal one" for the matrices of that LQR. So "the
  NMPC predicts with the factor" is said of its system model over the prediction horizon only.
- *Made in the running program.* `bench.py` gives one switch to the EKF and to the NMPC, so `mixed.py` of the study folder wraps
  the function that builds the NMPC, and no file of the pendulum is changed. A record made so does not say what was changed and
  cannot be made again from its own settings. The records of the two mixed cases are therefore kept out of the pendulum's
  results and are not in the Lab: they went to a temporary folder, and their numbers are in the logs and the json of the study
  folder.
- *Repeats:* three for each mixed case and each length, θ_2 at the start moved by 0, 1e-6 and 2e-6 rad. 12 closed-loop
  simulations, one at a time; 4 more for the check with the integration step halved; 3 controls of the way they are made.
- *The code:* the pendulum's branch `ekf-against-the-maths-page` at `eb84e2a`, not dirty, RunLab 1.31.0, this laptop. No process
  took more than 174 MB, and no memory cap was set.
- *Stabilized* and *an approach that falls back:* as in the entries before this one.
- *The floor* of a difference between two cases: the larger of the two ranges over the three repeats, and beside it what the
  number moves when the integration step is halved (under "Checks"). For the largest angle after the disturbance that range
  understates the floor: one control is a fourth closed-loop simulation of a condition of an earlier entry, and it lands 0.05
  deg outside the range of the three repeats (under "Checks").

**Predictions, said in the chat before the first closed-loop simulation.**
1. *The longer pendulum, the EKF alone:* stabilized in 0 of 3. Wrong if any is stabilized. From the entry of 2026-12-23 "the
   NMPC predicts with the learnt rod length", which has this case with beta = 0: 0 of 3.
2. *The shorter pendulum:* stabilized in 3 of 3 in both mixed cases. Wrong if any of the six is not. Said with it: the basis is
   weak. It is stabilized with both and with neither (the entry before this one).
3. *The largest angle after the disturbance goes with the NMPC's length,* for the shorter pendulum: below 3.65 deg with the EKF
   alone, above it with the NMPC alone. 3.65 deg is halfway between the 3.2 deg with neither and the 4.1 deg with both. Wrong if
   either is on the other side. The source is a sketch of mine, said as one, not on the maths page and not checked: near the
   unstable equilibrium the effect of the arm's acceleration on the pendulum goes with one over its length, so an NMPC whose
   system model has too long a pendulum moves the arm more than its plan needs, and the pendulum leans less. The seven
   conditions measured in the two entries before this one have that direction.
4. *The estimation error goes with the EKF's system model:* the RMS estimation error of θ̇_2 is below 10 deg/s with the EKF
   alone and above 10 deg/s with the NMPC alone, for both lengths. Wrong if either is on the other side. From the entry before
   this one: 2 to 4 deg/s with both, 19 to 30 deg/s with neither.
5. *s with the EKF alone:* within 0.01 of the true factor at the end of the record. Wrong if outside. From the entry before this
   one.

No prediction, so exploration: whether the longer pendulum is stabilized with the NMPC alone; which of the two uses halves the
time for the shorter pendulum; the arm's furthest angle.

**The results.** A range is over the three repeats. The estimation error "after the disturbance" is the RMS over the 0.3 s from
its start; it was added after the first reading, with no prediction.

The pendulum 30 % shorter than in the system model:

| case | stabilized | θ_2 first within 2 deg of the unstable equilibrium [s] | θ_2 within 2 deg for good [s] | approaches that fall back | largest angle of θ_2 from the unstable equilibrium after the disturbance [deg] | the arm's furthest angle from its start [deg] | RMS estimation error of θ̇_2, first second [deg/s] | the same, after the disturbance [deg/s] | s at the end |
|---|---|---|---|---|---|---|---|---|---|
| neither | 3 of 3 | 0.679 | 1.501 to 1.504 | 1 | 3.13 to 3.20 | 106 | 29.8 | 15.6 to 16.7 | |
| the EKF alone | 3 of 3 | 0.650 | 1.460 to 1.462 | 1 | 3.12 to 3.13 | 120 | 3.0 | 10.1 to 10.8 | 0.7002 |
| the NMPC alone | 3 of 3 | 0.434 | 0.771 to 0.773 | 0 | 5.12 to 5.25 | 57 | 23.6 | 19.0 to 19.3 | |
| both | 3 of 3 | 0.440 | 0.744 to 0.745 | 0 | 4.07 to 4.21 | 62 | 4.2 | 10.1 to 10.6 | 0.7007 |

The pendulum 30 % longer than in the system model. Its estimation error is over the first 0.635 s, which all 12 records of this
length cover:

| case | stabilized | θ_2 first within 2 deg of the unstable equilibrium [s] | θ_2 within 2 deg for good [s] | approaches that fall back | largest angle of θ_2 from the unstable equilibrium after the disturbance [deg] | the arm's furthest angle from its start [deg] | RMS estimation error of θ̇_2, first 0.635 s [deg/s] | the same, after the disturbance [deg/s] | s at the end |
|---|---|---|---|---|---|---|---|---|---|
| neither | 0 of 3 | never | none: the three end at 0.645 s | none counted: the three end while the pendulum falls back | none | 158 when the three end | 19.5 | none | |
| the EKF alone | 0 of 3 | never | none: the three end at 0.635 s | none counted: the three end while the pendulum falls back | none | 151 when the three end | 1.9 | none | 1.3003 to 1.3005, at 0.634 s |
| the NMPC alone | 3 of 3 | 0.567 | 0.731 | 0 | 2.21 to 2.24 | 104 | 16.9 | 5.1 to 5.5 | |
| both | 3 of 3 | 0.562 to 0.563 | 0.977 to 0.980 | 0 | 2.09 to 2.16 | 105 | 1.9 to 2.0 | 4.8 to 6.0 | 1.2999 to 1.3000 |

The figure of three of these numbers, the time from which θ_2 stays within 2 deg, the largest angle after the disturbance and
the estimation error of the first second, is `which-use-of-the-length-factor.png` in the study folder named under "Scripts": a
filled mark for each of the 24 closed-loop simulations that has the number, and a ring for the first repeat of each of the eight
conditions made again with the integration step halved. Colour says which length the NMPC predicts with, and the mark's shape
says whether the EKF estimates the factor.

- Prediction 1, the longer pendulum with the EKF alone: **confirmed.** 0 of 3. In the three, IPOPT does not converge at the OCP
  at t = 0.635 s, with the exit status "Infeasible_Problem_Detected" in the record, and the closed-loop simulation ends there:
  two sampling times of the NMPC before the OCP at which it ends with neither.
- Prediction 2, the shorter pendulum: **confirmed.** 6 of 6.
- Prediction 3, the largest angle after the disturbance: **confirmed.** 3.12 to 3.13 deg with the EKF alone and 5.12 to 5.25 deg
  with the NMPC alone, on the two sides of 3.65 deg. Not predicted, beside it: with the NMPC alone that angle is 1.06 deg larger
  than with both (the floor is 0.14 deg). So it does not go with the NMPC's length alone. The sketch named as the source is not
  checked by this result, and it says nothing of the 1.06 deg.
- Prediction 4, the estimation error: **confirmed.** 3.0 and 1.9 deg/s with the EKF alone, 23.6 and 16.9 deg/s with the NMPC
  alone.
- Prediction 5, s with the EKF alone: **confirmed.** 0.7002, and 1.3003 to 1.3005 at 0.634 s, where those records end.
- No prediction was made for the rest. What was measured:
  - *The NMPC's use of the factor carries the gain, for the longer pendulum.* It is stabilized in 3 of 3 with the NMPC alone and
    with both, and in 0 of 3 with the EKF alone and with neither. With the EKF alone the estimate is right when the closed-loop
    simulation ends: at 0.634 s the estimation errors of the two angular velocities are 1 and 2 deg/s, where they are 3 and 11
    deg/s with neither one sampling instant before its end. IPOPT does not converge all the same.
  - *And for the shorter pendulum.* θ_2 stays within 2 deg from 1.50 s with neither, 1.46 s with the EKF alone, 0.77 s with the
    NMPC alone and 0.74 s with both. The NMPC's length takes 0.72 to 0.73 s off, whatever the EKF's system model. The EKF's
    estimate takes 0.04 s off with the nominal length in the NMPC (the floor is 0.003 s, and it is 0.03 s with the integration
    step halved). The approach that falls back is there in the two cases with the nominal length in the NMPC, at 0.35 and 0.33
    s, and in neither of the two others. The arm goes 106 and 120 deg from its start in the first two, and 57 and 62 deg in the
    others.
  - *What the EKF's estimate changes alone,* with the nominal length in the NMPC: the estimation error of θ̇_2 is ten times
    smaller, for both lengths. For the shorter pendulum the time from which θ_2 stays within 2 deg is 0.04 s earlier, the
    largest angle after the disturbance is the same (0.03 deg smaller, inside the floor of 0.07 deg), and the arm goes 14 deg
    further. The longer pendulum is lost as with neither.
  - *Unexpected: the longer pendulum stays within 2 deg 0.25 s earlier with the NMPC alone than with both:* from 0.731 s for
    0.977 to 0.980 s. The floor is 0.003 s, and halving the integration step moves the two times by 0.003 s at most. With the
    NMPC alone θ_2 is first within 2 deg at 0.567 s and is outside again by at most 2.5 deg from 0.657 to 0.730 s. With both it
    is first within 2 deg at 0.563 s and is outside again by at most 5.0 deg until 0.979 s. The two cases differ in two things:
    the EKF's system model, and the factor that the NMPC has during the first tenth of a second. Which of the two does it is not
    measured.
  - *Unexpected: the shorter pendulum's largest angle after the disturbance is 1.06 deg larger with the NMPC alone than with
    both:* 5.12 to 5.25 deg for 4.07 to 4.21 deg. At the disturbance the NMPC has the factor 0.7 in one case and 0.7007 in the
    other, so what differs there is the EKF's system model. With the nominal length in the NMPC the same change of the EKF's
    system model does not move that angle (3.13 to 3.20 and 3.12 to 3.13 deg). For the longer pendulum the angle is 0.11 deg
    larger with the NMPC alone than with both: the range over three repeats is 0.07 deg, the control under "Checks" lands 0.05
    deg outside such a range, and I call it undecided.
- Measured beside the second unexpected result, and not an explanation: the RMS estimation error of θ̇_2 over the 0.3 s from the
  start of the disturbance. For the shorter pendulum it is 19.0 to 19.3 deg/s with the NMPC alone and 10.1 to 10.6 deg/s with
  both. With the nominal length in the NMPC it is 15.6 to 16.7 deg/s with neither and 10.1 to 10.8 deg/s with the EKF alone, and
  there the angle does not move. For the longer pendulum it is the same with the NMPC alone and with both, 5.1 to 5.5 and 4.8 to
  6.0 deg/s. So the larger error goes with the larger angle in one of the three comparisons, and with the same angle in the two
  others.
- Held beside the entry of 2026-12-23 "the NMPC predicts with the learnt rod length" (beta = 0, and the code of that day): its
  closed-loop simulations "with the nominal length" are the case "the EKF alone" of this entry. For the longer pendulum it has 0
  of 3, "a solve did not converge", and does not say at which OCP; with beta = 1 it is 0 of 3, and IPOPT does not converge
  at an OCP here as well.
- What the records show, in the first repeat of each of the four new conditions (`describe.log` of the study folder; the two
  other cases are described in the entry before this one):
  - *The shorter pendulum, the EKF alone:* the first approach falls back at 0.329 s, 62.2 deg short of the unstable equilibrium.
    At the second, θ_2 is within 2 deg at 0.650 s. It is then outside twice, by at most 7.4 deg until 0.857 s and by at most 4.2
    deg from 0.972 to 1.460 s. The arm goes 120 deg from its start. With neither the same happens 0.02 to 0.08 s later.
  - *The shorter pendulum, the NMPC alone:* one approach. θ_2 is first within 2 deg at 0.434 s, is outside again by at most 5.9
    deg until 0.770 s, and stays within 2 deg from there. The arm goes 57 deg from its start. After the disturbance θ_2 leaves
    the 2 deg twice, by at most 5.1 deg and then by at most 3.4 deg, and is back for good 0.215 s after the start of the
    disturbance.
  - *The longer pendulum, the EKF alone:* the pendulum comes to 6.6 deg from the unstable equilibrium at 0.551 s, where its
    angular velocity is within 1 deg/s of zero, and falls back. At 0.634 s it is 24.7 deg from the unstable equilibrium and
    moves away from it at 200 deg/s, and the arm is 151 deg from its start. Until then the motor torque is at one of its limits
    in 93 % of the sampling instants. IPOPT's Newton iterations at the last four OCPs are 16, 47, 355 and 254, and at the last,
    at 0.635 s, it does not converge. With neither the pendulum comes to 8.5 deg at 0.548 s and the closed-loop simulation ends
    at 0.645 s.
  - *The longer pendulum, the NMPC alone:* one approach. θ_2 is first within 2 deg at 0.567 s, is outside again by at most 2.5
    deg from 0.657 to 0.730 s, and stays within 2 deg from there. The arm goes 104 deg from its start.
  - *The arm outside the swing-up.* Between 2 s and the disturbance it is within 1.7 deg of its start with the EKF alone and the
    shorter pendulum, within 0.2 deg with the NMPC alone and the shorter pendulum, and within 0.8 deg with the NMPC alone and
    the longer one. After the disturbance it goes 12, 11 and 8 deg from its start.
  - *s with the EKF alone* is within 5 % of the true factor for good from 0.018 s for the shorter pendulum and from 0.022 s for
    the longer one, and within 1 % from 0.098 s and from 0.077 s. For the shorter pendulum it is constant from 0.607 s, the
    sampling instant before θ_2 first comes within 20 deg of the unstable equilibrium.
- Measured beside it, and not an explanation:
  - *IPOPT's Newton iterations.* With the NMPC alone an OCP takes 2.8 on average for the shorter pendulum and 3.4 to 3.5 for the
    longer one, and the largest count of a record is 48 and 85, at the first OCP. With the EKF alone and the shorter pendulum an
    OCP takes 4.0 on average; the largest count is 353, at the OCP at 0.265 s, before the approach that falls back at 0.329 s,
    and 7 OCPs of 1600 take more than 50. With the EKF alone and the longer pendulum an OCP takes 10.8 to 12.8 on average over
    the 128 OCPs of a record.

**Checks.**
- *The way the records are made.* With "Estimate length factor" on, the longer pendulum and the wrapping that passes on what
  `bench.py` asks for, the record is the one that the pendulum's own command made for the entry before this one, bit for bit:
  the time, the state, the input and the estimate.
- *What each NMPC was built with:* for each of the 19 closed-loop simulations `mixed.py` prints what `bench.py` asked for and
  what was built, and stops if an NMPC is built more than once for a simulation.
- *The NMPC handed the factor 1 is the NMPC with the nominal length.* With the right length and "Estimate length factor" off,
  the NMPC built with the length factor and handed 1 gives the inputs of the record with neither, of the entry of this date on
  the length factor, to 3e-12 mN m until 2.415 s: 483 OCPs in a row, the swing-up among them. From there the two records part.
  Both go on with the same motion: between 3 s and the disturbance the pendulum is within 0.15 deg of the unstable equilibrium,
  the arm moves over 0.4 to 0.5 deg and the input over 11 mN m. θ_2 stays within 2 deg from 0.911 s in both. The largest angle
  after the disturbance is 2.86 deg in one and 2.79 deg in the other, where the three repeats of that condition have 2.76 to
  2.81 deg: the control is a fourth closed-loop simulation of the condition, and it is 0.05 deg outside the range of the three.
- *The EKF estimating with the nominal length in the NMPC, and the right length:* the pendulum is stabilized, θ_2 stays within 2
  deg from 0.912 s (0.911 s with neither, 0.901 s with both), the largest angle after the disturbance is 2.75 deg (2.79 and 2.75
  deg), and s ends at 1.0000.
- *A case with a known answer for the factor.* The system model with the factor s is the system model of a pendulum s times as
  long at the same mass: at 1000 states, inputs and disturbances the two state derivatives differ by at most 5e-13 where their
  largest entries are 780 to 880 (rad/s and rad/s^2), for s = 0.7, 1 and 1.3 (`known.py`). For scale, the factor 1.3 and the
  nominal length differ by up to 240 there. That the OCP uses this model with the factor it is given is held by the pendulum's
  own test `test_the_ocp_is_the_one_of_the_maths_page`, with the factor 1.1. Not made: an NMPC built for the other pendulum,
  held beside the NMPC handed the factor. With beta = 1 the two are not the same OCP, since the terminal cost stays that of the
  nominal length; the entry of 2026-12-23 has that check with beta = 0.
- *The integration step of the simulated plant and of the EKF halved* (8 RK4 steps per ms for 4), in the first repeat of each of
  the four new conditions; the four of the entry before this one are read again beside them. Stabilized or not is the same in
  the eight.
  - *The three new conditions in which the pendulum is stabilized:* the time from which θ_2 stays within 2 deg moves by 0.003 s
    at most, the time at which it is first within 2 deg by less than 0.001 s, the largest angle after the disturbance by at most
    0.03 deg, the arm's furthest angle by at most 1 deg, and the estimation error by at most 0.1 deg/s.
  - *s at the end with the EKF alone and the shorter pendulum* is 0.7002 and, with the integration step halved, 0.6990. It is
    held from 0.607 s on, and the two records part before that. With both it moves by 0.0001 at most.
  - *The longer pendulum with the EKF alone:* with the integration step halved IPOPT does not converge at the same OCP, at 0.635
    s, with the same exit status, and the two records differ by less than 0.001 deg in θ_2. With neither the stop moves by one
    OCP (the entry before this one).
- *The solver:* no failed check in the nine new records in which the pendulum is stabilized, nor in the three of them made again
  with the integration step halved: IPOPT converged at every OCP. Each of the three records of the longer pendulum with the EKF
  alone has two failed checks: the OCP at 0.635 s at which IPOPT does not converge, and the state that is not finite one
  integration step later, which follows from the first. The residual of the energy balance is at most 2.1e-12 J in the 24
  records of the two tables.
- *The floor over the three repeats.* In the time from which θ_2 stays within 2 deg: 0.003 s at most. In the largest angle after
  the disturbance: 0.13 deg with the NMPC alone and the shorter pendulum, 0.01 deg with the EKF alone and the shorter pendulum,
  0.03 deg with the NMPC alone and the longer one. The arm's furthest angle is the same to 1 deg.
- *The three repeats of the stop with the EKF alone* end at the same OCP. Two agree in every digit that `describe.py` prints; in
  the third the nearest approach is 6.58 deg for 6.56 deg, and the counts of Newton iterations at the last four OCPs are 19, 52,
  190 and 173. As in the entries before this one, the 0 of 3 is one event, seen three times.

**Not known.**
- Why the shorter pendulum's largest angle after the disturbance is 1.1 deg larger with the NMPC alone than with both, when the
  EKF's estimate does not move that angle with the nominal length in the NMPC. The experiment that would tell whether the
  estimation error does it: the NMPC with the true factor, given the state of the simulated plant in place of the estimate.
- Why the longer pendulum stays within 2 deg 0.25 s earlier with the NMPC alone than with both. The experiment that would set
  the two differences apart: a fifth case, in which the EKF estimates the factor and the NMPC is handed the true factor as a
  constant.
- Whether a terminal cost of the true length would change any of this. It is that of the nominal length in all four cases.
- Whether the NMPC with the nominal length would stabilize the longer pendulum if IPOPT returned a solution at the OCP at which
  it stops, and whether that stop is the one of the pendulum's issue #37: as in the entry before this one. New here: it stops
  with a right estimate too.
- Why the sketch behind prediction 3 has the right direction. Not checked.
- The NMPC alone with beta = 0; other lengths than these two; another start; the length wrong together with another model
  parameter; the real-time iteration in place of IPOPT.

**Scripts.** `studies/length-which-use-2027-01-01/`, beside this file in project-notes, with a README that names each file:
`mixed.py` makes the 12 and the three controls (`mixed.log`, `controls.log`), `halve.py` is the check with the integration step
halved (`halve.log`), `use.py` holds the 12 beside the 12 of the entry before this one, with the controls and the halved step
(`use.log`, `use.json`), `describe.py` prints what the records are said to show (`describe.log`), `known.py` is the case with a
known answer (`known.log`), and `figure.py` draws `which-use-of-the-length-factor.png` from the json.
