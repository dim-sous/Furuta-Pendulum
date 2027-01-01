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

| # | case | amount by which the true angle passes its bound, at most: IPOPT | RTI |
|---|---|---|---|
| 20 | angle of the arm θ_1 within ±80 deg, hard | arm 0.00 deg | arm 0.00 deg |
| 21 | angle of the arm θ_1 within ±80 deg, soft | arm 0.00 deg | arm 0.00 deg |
| 22 | angle of the arm θ_1 within ±60 deg, hard | arm 0.00 deg | arm 0.00 deg |
| 23 | angle of the arm θ_1 within ±60 deg, soft | arm 0.05 deg | arm 0.06 deg |
| 24 | angle of the pendulum θ_2 within 10 deg of the unstable equilibrium, hard, started there | pendulum 0.01 deg | pendulum 0.03 deg |
| 25 | angle of the pendulum θ_2 within 10 deg of the unstable equilibrium, soft, started there | pendulum 0.02 deg | pendulum 0.00 deg |
| 26 | moving reference and every kind of constraint at once | arm 0.00 deg, pendulum 0.02 deg | arm 0.00 deg, pendulum 0.15 deg |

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
