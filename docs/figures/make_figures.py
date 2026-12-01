"""Figures for docs/METHODOLOGY.md.  Run:  python docs/figures/make_figures.py

Writes PNGs next to this script. Colors: surface #fcfcfb, ink #0b0b0b / #52514e, series
blue #2a78d6 (E), orange #eb6834 (B), aqua #1baf7a (third series, always direct-labelled).
"""
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, FancyArrowPatch, Polygon

OUT = os.path.dirname(os.path.abspath(__file__))
SURF, INK, INK2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e2e1dc"
BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
METAL, DIEL, LAYER = "#b9b8b2", "#dce8f6", "#f3dccf"

plt.rcParams.update({
    "figure.facecolor": SURF, "axes.facecolor": SURF, "savefig.facecolor": SURF,
    "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
    "text.color": INK, "font.size": 10.5, "axes.titlesize": 11.5, "axes.titleweight": "bold",
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": False,
    "lines.linewidth": 2.0, "legend.frameon": False, "mathtext.fontset": "dejavusans",
})


def save(fig, name):
    fig.savefig(os.path.join(OUT, name), dpi=150, bbox_inches="tight", pad_inches=0.15)
    plt.close(fig)


def chart_grid(ax):
    ax.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def arrow(ax, p, q, color, lw=2.0, ms=12, **kw):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=ms, color=color, lw=lw,
                                 shrinkA=0, shrinkB=0, **kw))


# ---------------------------------------------------------------------------------------------
# 1. The Yee cell
# ---------------------------------------------------------------------------------------------
def yee_cell():
    fig = plt.figure(figsize=(6.4, 5.6))
    ax = fig.add_subplot(projection="3d")
    ax.set_proj_type("ortho")
    ax.view_init(elev=22, azim=-58)
    c = np.array([[0, 0, 0], [1, 0, 0], [1, 1, 0], [0, 1, 0], [0, 0, 1], [1, 0, 1], [1, 1, 1], [0, 1, 1]], float)
    edges = [(0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7), (7, 4), (0, 4), (1, 5), (2, 6), (3, 7)]
    for a, b in edges:
        ax.plot(*zip(c[a], c[b]), color=INK2, lw=0.9, alpha=0.7)
    L = 0.32
    # E on the 12 edges (tangential), arrow centred on the edge midpoint
    for a, b in edges:
        m = 0.5 * (c[a] + c[b])
        d = c[b] - c[a]
        ax.quiver(*(m - 0.5 * L * d), *(L * d), color=BLUE, lw=2.2, arrow_length_ratio=0.35)
    # B normal to the 6 faces, at the face centres
    faces = {(0.5, 0.5, 0): (0, 0, 1), (0.5, 0.5, 1): (0, 0, 1), (0.5, 0, 0.5): (0, 1, 0),
             (0.5, 1, 0.5): (0, 1, 0), (0, 0.5, 0.5): (1, 0, 0), (1, 0.5, 0.5): (1, 0, 0)}
    for f, n in faces.items():
        f, n = np.array(f), np.array(n, float)
        ax.quiver(*(f - 0.5 * L * n), *(L * n), color=ORANGE, lw=2.2, arrow_length_ratio=0.35)
    lab = dict(fontsize=11, fontweight="bold")
    ax.text(0.5, -0.08, -0.10, r"$E_x$", color=BLUE, **lab)
    ax.text(1.06, 0.5, -0.08, r"$E_y$", color=BLUE, **lab)
    ax.text(-0.10, -0.04, 0.5, r"$E_z$", color=BLUE, **lab)
    ax.text(0.62, 0.5, 1.16, r"$B_z$", color=ORANGE, **lab)
    ax.text(1.20, 0.5, 0.55, r"$B_x$", color=ORANGE, **lab)
    ax.text(0.55, -0.22, 0.55, r"$B_y$", color=ORANGE, **lab)
    ax.text(-0.05, -0.05, -0.05, "(i, j, k)", color=INK2, fontsize=9, ha="right")
    ax.set_xlim(-0.15, 1.2); ax.set_ylim(-0.15, 1.2); ax.set_zlim(-0.15, 1.2)
    ax.set_box_aspect((1, 1, 1))
    ax.set_xlabel("x"); ax.set_ylabel("y"); ax.set_zlabel("z")
    ax.set_xticks([0, 1]); ax.set_yticks([0, 1]); ax.set_zticks([0, 1])
    for axis in (ax.xaxis, ax.yaxis, ax.zaxis):
        axis.set_pane_color((1, 1, 1, 0))
        axis._axinfo["grid"]["color"] = (0, 0, 0, 0)
    ax.set_title("One Yee cell: E on the edges (blue), B through the faces (orange)", pad=2)
    save(fig, "yee_cell.png")


# ---------------------------------------------------------------------------------------------
# 2. Discrete curls: Faraday around a face, Ampere around an edge
# ---------------------------------------------------------------------------------------------
def curl_loops():
    fig, axs = plt.subplots(1, 2, figsize=(9.6, 4.4))
    for ax in axs:
        ax.set_aspect("equal"); ax.axis("off"); ax.set_xlim(-0.6, 1.6); ax.set_ylim(-0.6, 1.6)
    # Faraday: E circulates round a face, B_z through it
    ax = axs[0]
    ax.add_patch(Rectangle((0, 0), 1, 1, fill=False, ec=INK2, lw=1.0))
    arrow(ax, (0.3, 0), (0.7, 0), BLUE); ax.text(0.5, -0.16, r"$E_x(i{+}\frac{1}{2},j)$", color=BLUE, ha="center")
    arrow(ax, (1, 0.3), (1, 0.7), BLUE); ax.text(1.07, 0.5, r"$E_y(i{+}1,j{+}\frac{1}{2})$", color=BLUE, va="center")
    arrow(ax, (0.7, 1), (0.3, 1), BLUE); ax.text(0.5, 1.07, r"$E_x(i{+}\frac{1}{2},j{+}1)$", color=BLUE, ha="center")
    arrow(ax, (0, 0.7), (0, 0.3), BLUE); ax.text(-0.07, 0.5, r"$E_y(i,j{+}\frac{1}{2})$", color=BLUE, va="center", ha="right")
    ax.add_patch(Circle((0.5, 0.5), 0.07, fc=SURF, ec=ORANGE, lw=2)); ax.add_patch(Circle((0.5, 0.5), 0.022, color=ORANGE))
    ax.text(0.5, 0.33, r"$B_z$", color=ORANGE, ha="center", fontsize=12)
    ax.set_title("Faraday: the circulation of E round a face\nchanges the B through it")
    ax.text(0.5, -0.5, r"$\partial_t B_z = -\oint \mathbf{E}\cdot d\mathbf{l}\;/\;\Delta^2$", ha="center", fontsize=11)
    # Ampere: B circulates round an edge (dual loop), E_z along it
    ax = axs[1]
    ax.add_patch(Rectangle((0, 0), 1, 1, fill=False, ec=ORANGE, lw=1.0, ls="--"))
    arrow(ax, (0.3, 0), (0.7, 0), ORANGE); ax.text(0.5, -0.16, r"$B_x$", color=ORANGE, ha="center")
    arrow(ax, (1, 0.3), (1, 0.7), ORANGE); ax.text(1.07, 0.5, r"$B_y$", color=ORANGE, va="center")
    arrow(ax, (0.7, 1), (0.3, 1), ORANGE); ax.text(0.5, 1.07, r"$B_x$", color=ORANGE, ha="center")
    arrow(ax, (0, 0.7), (0, 0.3), ORANGE); ax.text(-0.07, 0.5, r"$B_y$", color=ORANGE, va="center", ha="right")
    ax.add_patch(Circle((0.5, 0.5), 0.07, fc=SURF, ec=BLUE, lw=2)); ax.add_patch(Circle((0.5, 0.5), 0.022, color=BLUE))
    ax.text(0.5, 0.33, r"$E_z,\ J_z$", color=BLUE, ha="center", fontsize=12)
    ax.set_title("Ampère: the circulation of B round an edge\nchanges the E along it")
    ax.text(0.5, -0.5, r"$\varepsilon_r\,\partial_t E_z = \oint \mathbf{B}\cdot d\mathbf{l}\;/\;\Delta^2 - \sigma E_z - J_z$",
            ha="center", fontsize=11)
    save(fig, "curl_loops.png")


# ---------------------------------------------------------------------------------------------
# 3. Leapfrog in time
# ---------------------------------------------------------------------------------------------
def leapfrog():
    fig, ax = plt.subplots(figsize=(8.6, 2.6))
    ax.axis("off"); ax.set_xlim(-0.6, 3.6); ax.set_ylim(-0.95, 1.05)
    ax.plot([-0.4, 3.4], [0, 0], color=INK2, lw=1)
    for n in range(4):
        ax.plot(n, 0.45, "o", ms=13, color=BLUE)
        ax.text(n, 0.78, [r"$\mathbf{E}^{n-1}$", r"$\mathbf{E}^{n}$", r"$\mathbf{E}^{n+1}$", r"$\mathbf{E}^{n+2}$"][n],
                ha="center", color=BLUE, fontsize=12)
        ax.plot([n, n], [-0.04, 0.04], color=INK2, lw=1)
        ax.text(n + 0.04, 0.07, ["(n-1)Δt", "nΔt", "(n+1)Δt", "(n+2)Δt"][n], ha="left", va="bottom", color=INK2, fontsize=8.5)
    for n in range(3):
        x = n + 0.5
        ax.plot(x, -0.5, "s", ms=12, color=ORANGE)
        ax.text(x, -0.86, [r"$\mathbf{B}^{n-1/2}$", r"$\mathbf{B}^{n+1/2}$", r"$\mathbf{B}^{n+3/2}$"][n], ha="center",
                color=ORANGE, fontsize=12)
    kw = dict(connectionstyle="arc3,rad=-0.25")
    arrow(ax, (1.05, 0.36), (1.45, -0.42), INK2, lw=1.4, ms=10, **kw)
    ax.text(1.12, -0.42, "1. Faraday", fontsize=9, color=INK2, ha="right")
    arrow(ax, (1.55, -0.42), (1.95, 0.36), INK2, lw=1.4, ms=10, **kw)
    ax.text(1.88, -0.42, "2. Ampère", fontsize=9, color=INK2, ha="left")
    ax.text(3.45, 0.45, "E, J (sources)", va="center", fontsize=9, color=INK2)
    ax.text(3.45, -0.5, "B", va="center", fontsize=9, color=INK2)
    ax.set_title("Leapfrog: E and B are half a time step apart; each update uses only the latest other field")
    save(fig, "leapfrog.png")


# ---------------------------------------------------------------------------------------------
# 4. Numerical dispersion (chart)
# ---------------------------------------------------------------------------------------------
def dispersion():
    S = 0.5
    N = np.geomspace(5, 100, 200)

    def err(d):
        d = np.array(d, float) / np.linalg.norm(d)
        out = []
        for n in N:
            w = 2 * np.pi / n
            lhs = (np.sin(w * S / 2) / S) ** 2
            lo, hi = 0.0, np.pi
            for _ in range(80):
                k = 0.5 * (lo + hi)
                f = np.sum(np.sin(k * d / 2) ** 2) - lhs
                lo, hi = (k, hi) if f < 0 else (lo, k)
            out.append(100 * (w / k - 1))
        return np.array(out)

    fig, ax = plt.subplots(figsize=(7.2, 4.0))
    chart_grid(ax)
    series = [("along an axis", (1, 0, 0), BLUE), ("face diagonal", (1, 1, 0), ORANGE), ("body diagonal", (1, 1, 1), AQUA)]
    for name, d, col in series:
        e = err(d)
        ax.plot(N, e, color=col, label=name)
        ax.text(5.15, e[0], name, color=INK, fontsize=9, va="center", ha="left",
                bbox=dict(fc=SURF, ec="none", pad=0.5))
    ax.set_xscale("log")
    ax.set_xticks([5, 8, 10, 16, 20, 32, 40, 64, 100])
    ax.set_xticklabels(["5", "8", "10", "16", "20", "32", "40", "64", "100"])
    ax.set_xlabel("cells per wavelength")
    ax.set_ylabel("phase-velocity error (%)")
    ax.axhline(0, color=INK2, lw=0.8)
    ax.legend(loc="lower right")
    ax.set_title("Numerical dispersion at Courant number 0.5: waves on the grid are slightly slow")
    save(fig, "dispersion.png")


# ---------------------------------------------------------------------------------------------
# 5. Lossy update: exponential vs Crank-Nicolson decay factor (chart)
# ---------------------------------------------------------------------------------------------
def loss_update():
    x = np.geomspace(1e-2, 100, 400)
    fig, ax = plt.subplots(figsize=(7.2, 3.8))
    chart_grid(ax)
    ax.plot(x, np.exp(-x), color=BLUE, label=r"exponential, $e^{-x}$ (EM_Lab)")
    ax.plot(x, (1 - x / 2) / (1 + x / 2), color=ORANGE, label=r"Crank–Nicolson, $(1-x/2)/(1+x/2)$")
    ax.axhline(0, color=INK2, lw=0.8)
    ax.axvline(50, color=INK2, lw=0.8, ls=":")
    ax.text(42, 0.55, "metal\n(σ = 100, Δt = 0.5)", ha="right", fontsize=9, color=INK2)
    ax.text(3.2, -0.62, "negative: E flips sign\nevery step (ringing)", fontsize=9, color=INK2)
    ax.set_xscale("log")
    ax.set_xlabel(r"$x = \sigma\,\Delta t / \varepsilon$   (loss per time step)")
    ax.set_ylabel("factor multiplying E each step")
    ax.set_ylim(-1.05, 1.05)
    ax.legend(loc="lower left")
    ax.set_title("Updating E in a conductor: the exponential integrator never overshoots")
    save(fig, "loss_update.png")


# ---------------------------------------------------------------------------------------------
# 6. Voxels, staircasing and edge-averaged materials
# ---------------------------------------------------------------------------------------------
def staircase():
    fig, axs = plt.subplots(1, 2, figsize=(9.8, 4.6), gridspec_kw=dict(width_ratios=[1.15, 1]))
    ax = axs[0]
    n, r, c0 = 16, 5.6, 8.0
    for i in range(n):
        for j in range(n):
            inside = (i + 0.5 - c0) ** 2 + (j + 0.5 - c0) ** 2 <= r * r
            ax.add_patch(Rectangle((i, j), 1, 1, fc=METAL if inside else SURF, ec=GRID, lw=0.6))
    t = np.linspace(0, 2 * np.pi, 300)
    ax.plot(c0 + r * np.cos(t), c0 + r * np.sin(t), color=BLUE, lw=2)
    ax.text(c0, c0 + r + 1.0, "true surface", color=BLUE, ha="center", fontsize=9.5)
    ax.text(c0, c0, "cells whose centre\nis inside: metal", ha="center", va="center", fontsize=9.5, color=INK)
    ax.set_xlim(0, n); ax.set_ylim(0, n); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title("Voxels: a curved surface becomes a staircase")
    ax = axs[1]
    ax.set_xlim(-1.25, 1.25); ax.set_ylim(-1.35, 1.25); ax.set_aspect("equal"); ax.axis("off")
    cols = {(-1, 0): METAL, (0, 0): DIEL, (-1, -1): METAL, (0, -1): DIEL}
    names = {(-1, 0): "metal\nσ = 100", (0, 0): "dielectric\nε_r = 4", (-1, -1): "metal\nσ = 100", (0, -1): "dielectric\nε_r = 4"}
    for (i, j), fc in cols.items():
        ax.add_patch(Rectangle((i, j), 1, 1, fc=fc, ec=INK2, lw=1))
        ax.text(i + 0.5, j + 0.5, names[(i, j)], ha="center", va="center", fontsize=9)
    ax.add_patch(Circle((0, 0), 0.09, fc=SURF, ec=BLUE, lw=2.2)); ax.add_patch(Circle((0, 0), 0.03, color=BLUE))
    ax.text(0.12, 0.1, r"$E_z$ edge", color=BLUE, fontsize=10.5)
    ax.text(0, -1.25, r"edge: $\sigma = \frac{100+100+0+0}{4} = 50$,  $\varepsilon_r = \frac{1+1+4+4}{4} = 2.5$",
            ha="center", fontsize=10)
    ax.set_title("Each E edge averages the 4 cells around it")
    save(fig, "staircase.png")


# ---------------------------------------------------------------------------------------------
# 7. Thin-wire sub-cell model
# ---------------------------------------------------------------------------------------------
def thin_wire():
    fig, axs = plt.subplots(1, 2, figsize=(9.8, 4.2), gridspec_kw=dict(width_ratios=[1, 1.15]))
    ax = axs[0]
    ax.set_xlim(-1.3, 1.3); ax.set_ylim(-1.3, 1.3); ax.set_aspect("equal"); ax.axis("off")
    for k in (-1, 0, 1):
        ax.plot([-1.2, 1.2], [k, k], color=GRID, lw=1); ax.plot([k, k], [-1.2, 1.2], color=GRID, lw=1)
    for rr in (0.25, 0.45, 0.7, 1.0):
        ax.add_patch(Circle((0, 0), rr, fill=False, ec=ORANGE, lw=0.8, ls=":", alpha=0.8))
    ax.add_patch(Circle((0, 0), 0.06, color=INK))
    ax.text(-0.1, -0.16, "wire, radius a", fontsize=9, ha="right", va="top")
    for (p, q) in [((0.5, -0.18), (0.5, 0.18)), ((-0.5, 0.18), (-0.5, -0.18)), ((0.18, 0.5), (-0.18, 0.5)), ((-0.18, -0.5), (0.18, -0.5))]:
        arrow(ax, p, q, ORANGE)
    ax.text(0.62, 0.24, r"$B$ samples", color=ORANGE, fontsize=9.5, va="center")
    ax.text(0, -1.28, "true field ∝ 1/r between the wire and the B samples", ha="center", fontsize=9.5, color=INK2)
    ax.set_title("A wire much thinner than a cell")
    ax = axs[1]
    chart_grid(ax)
    a = np.geomspace(0.005, 0.4, 200)
    ax.plot(a, 2 / np.log(1 / a), color=BLUE)
    ax.axhline(1, color=INK2, lw=0.8, ls=":")
    ax.axvline(np.exp(-2), color=INK2, lw=0.8, ls=":")
    ax.text(0.0055, 1.45, "factor 1 at a = 0.135 Δ:\nthe plain grid's own\nequivalent wire radius", fontsize=9, color=INK2)
    ax.set_xscale("log")
    ax.set_xlabel("wire radius a / cell size Δ")
    ax.set_ylabel("factor on the axial-E terms")
    ax.set_title(r"Umashankar–Taflove correction $2/\ln(\Delta/a)$")
    save(fig, "thin_wire.png")


# ---------------------------------------------------------------------------------------------
# 8. Lumped feed: Thevenin source and its Norton equivalent on the gap edge
# ---------------------------------------------------------------------------------------------
def feed():
    fig, ax = plt.subplots(figsize=(9.6, 3.6))
    ax.set_xlim(0, 13.6); ax.set_ylim(-0.4, 4.2); ax.set_aspect("equal"); ax.axis("off")
    # dipole with a gap
    ax.plot([1.2, 1.2], [0.2, 1.7], color=INK, lw=3); ax.plot([1.2, 1.2], [2.3, 3.8], color=INK, lw=3)
    ax.plot([1.2, 1.2], [1.7, 2.3], color=BLUE, lw=3, ls=(0, (1, 1)))
    ax.text(1.45, 2.0, "gap edge", color=BLUE, va="center", fontsize=9.5)
    ax.text(1.2, -0.25, "wire antenna", ha="center", fontsize=9.5, color=INK2)

    def resistor(x0, y0, x1, y1):
        xs = np.linspace(0, 1, 13)
        zig = np.array([0, .5, -.5, .5, -.5, .5, -.5, .5, -.5, .5, -.5, .5, 0]) * 0.18
        p, q = np.array([x0, y0]), np.array([x1, y1])
        d = q - p; nrm = np.array([-d[1], d[0]]) / np.linalg.norm(d)
        pts = p[None] + xs[:, None] * d[None] + zig[:, None] * nrm[None]
        ax.plot(pts[:, 0], pts[:, 1], color=INK, lw=1.6)

    # Thevenin
    x = 4.0
    ax.add_patch(Circle((x, 2.0), 0.4, fill=False, ec=INK, lw=1.6)); ax.text(x, 2.0, "~", ha="center", va="center", fontsize=14)
    ax.text(x - 0.55, 2.0, r"$V_s$", ha="right", va="center")
    ax.plot([x, x], [2.4, 3.3], color=INK, lw=1.6); ax.plot([x, x], [1.6, 0.7], color=INK, lw=1.6)
    resistor(x, 3.3, x + 1.6, 3.3); ax.text(x + 0.8, 3.65, r"$R_s$", ha="center")
    ax.plot([x + 1.6, x + 2.2], [3.3, 3.3], color=INK, lw=1.6); ax.plot([x, x + 2.2], [0.7, 0.7], color=INK, lw=1.6)
    ax.plot(x + 2.2, 3.3, "o", color=BLUE); ax.plot(x + 2.2, 0.7, "o", color=BLUE)
    ax.text(x + 2.4, 2.0, "antenna\nterminals", va="center", fontsize=9.5, color=INK2)
    ax.text(x + 1.0, -0.25, "transmitter: EMF behind a resistance", ha="center", fontsize=9.5, color=INK2)
    ax.text(8.0, 2.0, "=", fontsize=18, ha="center", va="center")
    # Norton
    x = 10.0
    ax.plot([x, x + 2.4], [3.3, 3.3], color=INK, lw=1.6); ax.plot([x, x + 2.4], [0.7, 0.7], color=INK, lw=1.6)
    ax.add_patch(Circle((x, 2.0), 0.4, fill=False, ec=INK, lw=1.6))
    arrow(ax, (x, 1.75), (x, 2.3), INK, lw=1.4, ms=9)
    ax.plot([x, x], [2.4, 3.3], color=INK, lw=1.6); ax.plot([x, x], [1.6, 0.7], color=INK, lw=1.6)
    ax.text(x - 0.5, 2.0, r"$V_s/R_s$", ha="right", va="center")
    resistor(x + 1.2, 3.3, x + 1.2, 0.7); ax.text(x + 1.45, 2.0, r"$1/R_s$", va="center")
    ax.plot(x + 2.4, 3.3, "o", color=BLUE); ax.plot(x + 2.4, 0.7, "o", color=BLUE)
    ax.text(x + 1.2, -0.25, "on the grid: conductance + impressed current", ha="center", fontsize=9.5, color=INK2)
    ax.set_title("A feed is a resistive voltage source, built into the gap edge as its Norton equivalent")
    save(fig, "feed.png")


# ---------------------------------------------------------------------------------------------
# 9. The computational domain: absorbing layer, PEC wall, Huygens box
# ---------------------------------------------------------------------------------------------
def domain():
    fig, ax = plt.subplots(figsize=(7.4, 5.2))
    ax.set_xlim(-0.5, 10.6); ax.set_ylim(-0.6, 8.3); ax.set_aspect("equal"); ax.axis("off")
    W, H, t = 10, 7.6, 1.2
    ax.add_patch(Rectangle((0, 0), W, H, fc=LAYER, ec="none"))
    ax.add_patch(Rectangle((t, t), W - 2 * t, H - 2 * t, fc=SURF, ec="none"))
    ax.add_patch(Rectangle((0, 0), W, H, fill=False, ec=INK, lw=3))
    ax.text(W / 2, t / 2, "absorbing layer: graded σ and σ_m (16 cells)", ha="center", va="center", fontsize=9.5)
    ax.text(W + 0.15, H / 2, "PEC wall\n(E = 0)", va="center", fontsize=9.5)
    hb = Rectangle((2.6, 2.0), 4.8, 3.6, fill=False, ec=BLUE, lw=1.6, ls="--")
    ax.add_patch(hb)
    ax.text(2.7, 5.75, "Huygens box (far_field)", color=BLUE, fontsize=9.5)
    ax.plot([5.0, 5.0], [2.7, 3.65], color=INK, lw=3); ax.plot([5.0, 5.0], [3.95, 4.9], color=INK, lw=3)
    ax.text(5.15, 3.8, "antenna", va="center", fontsize=9.5)
    arrow(ax, (7.4, 3.0), (7.95, 3.0), BLUE, lw=1.6, ms=10)
    ax.text(8.0, 3.0, r"$\hat n$", color=BLUE, va="center")
    ax.text(7.55, 2.6, r"$\mathbf{J}_s=\hat n\times\mathbf{H}$" + "\n" + r"$\mathbf{M}_s=-\hat n\times\mathbf{E}$",
            fontsize=9.5, color=BLUE, va="top")
    arrow(ax, (5.0, 3.8), (8.5, 6.1), ORANGE, lw=1.6, ms=10)
    ax.text(5.3, 6.12, r"far field in direction $\hat r$", color=INK, fontsize=9.5)
    ax.text(W / 2, t + 0.35, "interior: objects, sources, instruments", ha="center", va="center",
            fontsize=9.5, color=INK2)
    ax.set_title("The computational domain")
    save(fig, "domain.png")


# ---------------------------------------------------------------------------------------------
# 10. Absorbing-layer conductivity profile (chart)
# ---------------------------------------------------------------------------------------------
def pml_profile():
    L, smax, g = 16, 1.6, 3.0
    d = np.linspace(0, L, 300)
    s = smax * (np.exp(g * d / L) - 1) / (np.exp(g) - 1)
    fig, ax = plt.subplots(figsize=(7.0, 3.4))
    chart_grid(ax)
    ax.plot(d, s, color=BLUE)
    ax.fill_between(d, 0, s, color=BLUE, alpha=0.12, lw=0)
    ax.set_xlabel("depth into the layer (cells)")
    ax.set_ylabel(r"$\sigma = \sigma_m$  (normalized)")
    integ = smax * L / (np.exp(g) - 1) * ((np.exp(g) - 1) / g - 1)
    ax.text(1.0, 1.25, f"∫σ dx = {integ:.2f}\nround trip at normal incidence:\n"
            f"R = exp(−2∫σ dx) ≈ {np.exp(-2 * integ):.0e}", fontsize=9.5, color=INK)
    ax.set_xlim(0, L)
    ax.set_title(r"Graded absorber: $\sigma(u)=\sigma_{max}\,(e^{gu}-1)/(e^{g}-1)$, $\sigma_{max}=1.6$, $g=3$")
    save(fig, "pml_profile.png")


if __name__ == "__main__":
    for f in (yee_cell, curl_loops, leapfrog, dispersion, loss_update, staircase, thin_wire, feed, domain, pml_profile):
        f()
        print("wrote", f.__name__)
