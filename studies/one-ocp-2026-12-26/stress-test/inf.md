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
