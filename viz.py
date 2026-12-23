"""Drawing: the 3D scene of a run, played on its card in the Lab, and the two figures (PNG) of the friction
identification (sysid.py). Angles are shown in degrees, everything else in SI units.

Each entity (arm, pendulum, motor, friction) keeps one colour in every drawing.
"""
import textwrap

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import config as c
import model

LIGHT = dict(surface="#fcfcfb", ink="#0b0b0b", muted="#898781", grid="#e1e0d9", axis="#c3c2b7",
             arm="#2a78d6", pend="#eb6834", motor="#1baf7a", friction="#e87ba4", critical="#d03b3b")


def _style(ax, palette, fontsize):
    ax.set_facecolor(palette["surface"])
    ax.grid(True, color=palette["grid"], linewidth=0.8)
    ax.set_axisbelow(True)
    for spine in ax.spines.values():
        spine.set_color(palette["axis"])
    ax.tick_params(colors=palette["axis"], labelcolor=palette["muted"], labelsize=fontsize)
    ax.xaxis.label.set(color=palette["ink"], size=fontsize)
    ax.yaxis.label.set(color=palette["ink"], size=fontsize)


def _legend(ax, palette, fontsize, **placement):
    """Legend outside the plot area, so it never hides data."""
    ax.legend(fontsize=fontsize, labelcolor=palette["ink"], frameon=False, borderaxespad=0.3, **placement)


def _flag(ax, palette, fontsize, failed_checks, width):
    """Failed checks in red above the panel, wrapped at `width` characters, so a doubtful result is never
    mistaken for a good one."""
    if failed_checks:
        ax.set_title("\n".join(textwrap.fill(f"⚠ CHECK FAILED: {m}", width) for m in failed_checks), loc="left",
                     fontsize=fontsize, color=palette["critical"])


def friction_figure(path, t, u, x, torques, omega, k_mid, b, tau_c, true_friction, failed_checks):
    """The friction identification (sysid.py): the torque staircase and the arm speed against time, with each
    level's speed as measured from the encoder at the middle of its averaging window (samples k_mid); then the
    friction curve: the measured points (omega, torques), the fitted b omega + tau_C sign(omega) and the truth's
    true_friction(omega), over the whole range and zoomed to |omega| <= 1 rad/s."""
    palette, fontsize, lw = LIGHT, 10, 1.5
    fig, ax = plt.subplots(4, 1, figsize=(10, 15), facecolor=palette["surface"], layout="constrained")
    for a in ax:
        _style(a, palette, fontsize)
    ax[0].stairs(u, t, color=palette["motor"], lw=lw, baseline=None)
    ax[0].set_ylabel("motor torque [N m]")
    ax[0].set_title("the experiment: constant torques, no controller", loc="left", fontsize=fontsize,
                    color=palette["muted"])
    ax[1].plot(t, x[:, 2], color=palette["arm"], lw=lw, label="true arm speed")
    ax[1].plot(t[k_mid], omega, "o", color=palette["ink"], ms=4, label="measured from the encoder")
    ax[1].set_ylabel("arm θ̇ [rad/s]")
    ax[1].set_xlabel("time [s]")
    ax[1].sharex(ax[0])
    _legend(ax[1], palette, fontsize, loc="upper left", bbox_to_anchor=(1.0, 1.0))
    for a, span in [(ax[2], 1.05 * np.max(np.abs(omega))), (ax[3], 1.0)]:
        w = np.linspace(-span, span, 2001)
        a.plot(w, [true_friction(wi) for wi in w], color=palette["friction"], lw=3 * lw, label="truth (Stribeck)")
        for side in (w[w < 0], w[w > 0]):              # the fit jumps by 2 tau_C at 0: draw each side apart
            a.plot(side, b * side + tau_c * np.sign(side), color=palette["ink"], lw=lw, ls="--",
                   label="fit: b ω + τ_C sign ω" if side[0] > 0 else None)
        inside = np.abs(omega) <= span
        a.plot(omega[inside], torques[inside], "o", color=palette["arm"], ms=5, label="measured points")
        a.set_xlabel("arm speed ω [rad/s]")
        a.set_ylabel("friction torque [N m]")
        _legend(a, palette, fontsize, loc="upper left", bbox_to_anchor=(1.0, 1.0))
    ax[2].set_title(f"friction curve: b = {b:.4e} N m s/rad, τ_C = {tau_c:.4e} N m", loc="left", fontsize=fontsize,
                    color=palette["muted"])
    ax[3].set_title("zoom: low speeds, where viscous + Coulomb cannot follow the Stribeck peak", loc="left",
                    fontsize=fontsize, color=palette["muted"])
    ax[3].set_ylim(-1.5 * np.max(np.abs(torques[np.abs(omega) <= 1.0])), 1.5 * np.max(np.abs(torques[np.abs(omega) <= 1.0])))
    _flag(ax[0], palette, fontsize, failed_checks, width=110)
    fig.suptitle("friction identification, step 1: steady states", color=palette["ink"], fontsize=13)
    fig.savefig(path, dpi=150, facecolor=palette["surface"])
    plt.close(fig)


def likelihood_figure(path, b_grid, tau_grid, nll, step1, truth, settings, failed_checks, diagnostic=False):
    """The likelihood surface (sysid.py, step 2a): the EKF's negative log-likelihood above its grid minimum, as
    filled contours over (b, tau_C), one hue from light (near the minimum) to dark; the grid points, the grid
    minimum, step 1's estimate step1 = (b, tau_C) and the truth's viscous and Coulomb values; grid points where the
    filter broke are crossed."""
    palette, fontsize = LIGHT, 10
    fig, ax = plt.subplots(figsize=(9, 7), facecolor=palette["surface"], layout="constrained")
    _style(ax, palette, fontsize)
    finite = np.isfinite(nll)
    excess = np.where(finite, nll - np.min(nll[finite]), np.nan)
    levels = [0, 0.5, 2, 5, 10, 20, 50, 100, 200, 500, 1000]
    levels = [lv for lv in levels if lv < np.nanmax(excess)] + [np.nanmax(excess)]
    B, T = np.meshgrid(b_grid, tau_grid, indexing="ij")
    filled = ax.contourf(B, T, excess, levels=levels, cmap="Purples")
    ax.contour(B, T, excess, levels=levels, colors=palette["surface"], linewidths=0.8)
    bar = fig.colorbar(filled, ax=ax)
    bar.set_label("NLL − grid minimum", color=palette["ink"], fontsize=fontsize)
    bar.ax.tick_params(labelcolor=palette["muted"], labelsize=fontsize)
    ax.plot(B[finite], T[finite], ".", color=palette["muted"], ms=3)
    if not finite.all():
        ax.plot(B[~finite], T[~finite], "x", color=palette["critical"], ms=8, mew=2, label="EKF broke")
    i, j = np.unravel_index(np.nanargmin(excess), excess.shape)
    ax.plot(b_grid[i], tau_grid[j], "o", color=palette["ink"], ms=9, mfc="none", mew=2, label="grid minimum")
    ax.plot(*step1, "s", color=palette["arm"], ms=8, label="step 1 (steady states)")
    ax.plot(*truth, "*", color=palette["friction"], ms=14,
            label="truth (viscous, Coulomb)" if diagnostic else "truth (viscous, Coulomb; plus a Stribeck peak)")
    ax.set_xlabel("viscous b [N m s/rad]")
    ax.set_ylabel("Coulomb τ_C [N m]")
    ax.set_title(f"{settings['duration']:g} s of open-loop torque pulses, EKF Q_c = {settings['Q_c']:g} (N m)² s",
                 loc="left", fontsize=fontsize, color=palette["muted"])
    _legend(ax, palette, fontsize, loc="upper left", bbox_to_anchor=(0.0, -0.1), ncol=2)
    _flag(ax, palette, fontsize, failed_checks, width=90)
    fig.suptitle("DIAGNOSTIC, truth inside the model class (viscous + Coulomb): the likelihood surface" if diagnostic
                 else "friction identification, step 2a: the likelihood surface",
                 color=palette["critical"] if diagnostic else palette["ink"], fontsize=13)
    fig.savefig(path, dpi=150, facecolor=palette["surface"])
    plt.close(fig)


# The scene's Play button, in the page that shows it: the clock picks each frame, so the run plays in real time on any
# computer; a slow one skips frames. A click, or a hand on the slider, ends what was playing.
PLAY = """
var g = document.getElementById('{plot_id}'), slider = g.layout.sliders[0], last = slider.steps.length - 1, playing = 0;
g.on('plotly_sliderstart', function () { playing += 1; });
g.on('plotly_buttonclicked', function (click) {
  var mine = playing += 1, from = slider.active || 0;
  if (click.button.label !== 'Play') return;
  var began = performance.now() - (from < last ? 1000 * from / FPS : 0);
  (function next() {
    if (mine !== playing) return;
    var k = Math.min(Math.round((performance.now() - began) / 1000 * FPS), last);
    Plotly.animate(g, [slider.steps[k].label], {mode: 'immediate', frame: {duration: 0, redraw: true},
                                                transition: {duration: 0}})
      .then(function () { if (k < last) requestAnimationFrame(next); });
  })();
});""".replace("FPS", str(c.SCENE_FPS))


def scene(t, x, plant):
    """The run in 3D: the motor post, the circle the arm sweeps, the arm, the pendulum and the last c.TRAIL_S seconds of
    its tip's path. A plotly figure, as a dict, with one frame every 1 / c.SCENE_FPS s, which PLAY plays."""
    dt = c.DT
    shown = np.round(np.arange(int(round(t[-1] * c.SCENE_FPS, 9)) + 1) / (c.SCENE_FPS * dt)).astype(int)
    pivot, tip = (np.round(np.asarray(a).T, 5) for a in model.points(plant).map(len(t))(x[:, :2].T))
    stride = max(1, round(0.01 / dt))                               # a point of the trail every 10 ms

    def lines(k):
        trail = tip[max(0, k - round(c.TRAIL_S / dt)):k + 1][::-stride][::-1]
        return [dict(zip("xyz", np.transpose(points).tolist()), type="scatter3d")
                for points in (np.array([[0, 0, 0], pivot[k]]), np.array([pivot[k], tip[k]]), trail)]

    reach, floor = float(np.hypot(plant["l_arm"], plant["l_pend"])), -1.25 * plant["l_pend"]
    ring = np.linspace(0, 2 * np.pi, 73)
    still = [dict(type="scatter3d", x=[0, 0], y=[0, 0], z=[floor, 0], line=dict(color=LIGHT["muted"], width=12)),
             dict(type="scatter3d", x=(plant["l_arm"] * np.cos(ring)).tolist(),
                  y=(plant["l_arm"] * np.sin(ring)).tolist(), z=[0.0] * len(ring),
                  line=dict(color=LIGHT["axis"], width=2))]
    looks = [dict(name="Arm", line=dict(color=LIGHT["arm"], width=10)),
             dict(name="Pendulum", line=dict(color=LIGHT["pend"], width=10)),
             dict(name="Path of the tip", line=dict(color=LIGHT["pend"], width=2))]
    moving = [line | look | dict(mode="lines", showlegend=True) for line, look in zip(lines(0), looks)]
    frames = [dict(name=f"{t[k]:.2f}", data=lines(k), traces=[2, 3, 4]) for k in shown]
    jump = dict(frame=dict(duration=0, redraw=True), transition=dict(duration=0), mode="immediate")
    axis = dict(visible=False)
    return dict(
        data=[line | dict(mode="lines", showlegend=False, hoverinfo="skip") for line in still] + moving, frames=frames,
        layout=dict(
            height=520, margin=dict(l=0, r=0, t=0, b=0), legend=dict(x=0.02, y=0.98), uirevision="scene",
            scene=dict(xaxis=axis | dict(range=[-reach, reach]), yaxis=axis | dict(range=[-reach, reach]),
                       zaxis=axis | dict(range=[floor, plant["l_pend"]]), aspectmode="data",
                       camera=dict(eye=dict(x=0.9, y=-1.5, z=0.6))),
            updatemenus=[dict(type="buttons", direction="left", x=0.02, y=0.02, xanchor="left", yanchor="bottom",
                              buttons=[dict(label=label, method="skip") for label in ("Play", "Pause")])],
            sliders=[dict(active=0, x=0.2, len=0.78, y=0.08, currentvalue=dict(prefix="t = ", suffix=" s"),
                          steps=[dict(label=f["name"], method="animate", args=[[f["name"]], jump]) for f in frames])]))
