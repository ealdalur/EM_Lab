# How EM_Lab Solves Maxwell's Equations

EM_Lab simulates electromagnetic waves with the **finite-difference time-domain (FDTD) method**, the scheme Kane Yee introduced in 1966. This document starts from Maxwell's equations and follows the method's steps one at a time: what is discretized and how, why the method works, and what it assumes and leaves out along the way. Each step points to the shader or source file that implements it.

It assumes vector calculus (curl, divergence, the integral theorems) and basic electromagnetics. Conversions between the solver's normalized units and SI units are in [UNITS.md](UNITS.md); the scene scripting interface is in [SCRIPTING.md](SCRIPTING.md).

Contents:
1. [Maxwell's equations](#1-maxwells-equations)
2. [Only the two curl equations need to be solved](#2-only-the-two-curl-equations-need-to-be-solved)
3. [Normalized units](#3-normalized-units)
4. [Discretizing space: the Yee lattice](#4-discretizing-space-the-yee-lattice)
5. [Discretizing time: leapfrog](#5-discretizing-time-leapfrog)
6. [Conductors and losses: the exponential update](#6-conductors-and-losses-the-exponential-update)
7. [Stability and numerical dispersion](#7-stability-and-numerical-dispersion)
8. [Materials on the grid](#8-materials-on-the-grid)
9. [Wires thinner than a cell](#9-wires-thinner-than-a-cell)
10. [Sources and feeds](#10-sources-and-feeds)
11. [The boundary: an absorbing layer](#11-the-boundary-an-absorbing-layer)
12. [From fields to engineering quantities](#12-from-fields-to-engineering-quantities)
13. [Assumptions and simplifications](#13-assumptions-and-simplifications)
14. [Limitations](#14-limitations)
15. [Where it is in the code](#15-where-it-is-in-the-code)
16. [References](#16-references)

---

## 1. Maxwell's equations

In a medium described by its permittivity ε, permeability μ and conductivity σ, with an impressed (source) current density **J**ₛ, Maxwell's equations in differential form are:

$$\nabla\times\mathbf{E} = -\frac{\partial \mathbf{B}}{\partial t} \qquad \text{(Faraday)}$$

$$\nabla\times\mathbf{H} = \frac{\partial \mathbf{D}}{\partial t} + \sigma\mathbf{E} + \mathbf{J}_s \qquad \text{(Ampère–Maxwell)}$$

$$\nabla\cdot\mathbf{D} = \rho \qquad \nabla\cdot\mathbf{B} = 0 \qquad \text{(Gauss)}$$

They are closed by the **constitutive relations**:

$$\mathbf{D} = \varepsilon_0\varepsilon_r\,\mathbf{E}, \qquad \mathbf{B} = \mu_0\mu_r\,\mathbf{H}, \qquad \mathbf{J}_c = \sigma\mathbf{E}$$

The integral forms say the same thing and are the ones the grid literally implements (§4):

$$\oint_{\partial S}\mathbf{E}\cdot d\mathbf{l} = -\frac{d}{dt}\iint_S \mathbf{B}\cdot d\mathbf{A}, \qquad
\oint_{\partial S}\mathbf{H}\cdot d\mathbf{l} = \iint_S\left(\frac{\partial \mathbf{D}}{\partial t} + \sigma\mathbf{E} + \mathbf{J}_s\right)\cdot d\mathbf{A}$$

**Assumptions made already**, before any discretization:
- **Macroscopic fields.** E, B, D and H are averages over many atoms; materials enter only through ε, μ and σ. Individual charges and quantum effects are absent.
- **Linear media.** ε, μ and σ don't depend on the field strength, so doubling the sources doubles every field. That is why the field scale is free (see [UNITS.md](UNITS.md)).
- **Isotropic, local, instantaneous response.** ε, μ and σ are scalars, the same in every direction, and they don't depend on frequency: D(t) depends on E(t) at the same instant and place. Real materials are dispersive (their ε varies with frequency); here they aren't.
- **Non-magnetic materials, μ_r = 1.** EM_Lab has no magnetic materials (no ferrites, no iron), so B = μ₀H everywhere.

---

## 2. Only the two curl equations need to be solved

The two **curl** equations are evolution equations: they say how B and E change in time. The two **divergence** equations look like extra conditions, but they're carried along automatically. Take the divergence of Faraday's law. The divergence of a curl is identically zero, so

$$\frac{\partial}{\partial t}(\nabla\cdot\mathbf{B}) = -\nabla\cdot(\nabla\times\mathbf{E}) = 0$$

If ∇·**B** = 0 at the start (all fields zero), it stays zero forever. In the same way, the divergence of Ampère's law, combined with charge conservation ∂ρ/∂t + ∇·**J** = 0, keeps Gauss's law for D satisfied, with ρ being whatever charge the currents have moved.

So the solver only marches the two curl equations in time. It never stores charge density: charge is wherever ∇·D says it is. §4 shows that this property survives discretization exactly. It's one of the reasons the Yee scheme is so robust.

---

## 3. Normalized units

The solver works in units where

$$c = \varepsilon_0 = \mu_0 = 1, \qquad \eta_0 = \sqrt{\mu_0/\varepsilon_0} = 1, \qquad \Delta = 1 \text{ (one cell)}$$

Time is then measured in units of Δ/c, the time light takes to cross a cell. The magnetic field is stored as c**B**, which has the same units as **E**: in a vacuum plane wave |**E**| = |c**B**|, and the Poynting vector is simply **S** = **E** × **B**. With μ_r = 1, **H** = **B** in these units. The working equations become:

$$\boxed{\;\frac{\partial \mathbf{B}}{\partial t} = -\nabla\times\mathbf{E}\;}\qquad\qquad
\boxed{\;\varepsilon_r\frac{\partial \mathbf{E}}{\partial t} = \nabla\times\mathbf{B} - \sigma\mathbf{E} - \mathbf{J}_s\;}$$

Written out, these are six coupled scalar equations, for example

$$\frac{\partial B_x}{\partial t} = -\left(\frac{\partial E_z}{\partial y} - \frac{\partial E_y}{\partial z}\right), \qquad
\varepsilon_r\frac{\partial E_x}{\partial t} = \left(\frac{\partial B_z}{\partial y} - \frac{\partial B_y}{\partial z}\right) - \sigma E_x - J_x$$

and their cyclic permutations. A normalized conductivity σ = 1 corresponds to σ_SI = 1/(η₀Δ) S/m, so in SI σ_SI = σ / (η₀Δ). [UNITS.md](UNITS.md) has every conversion.

---

## 4. Discretizing space: the Yee lattice

Each derivative is replaced by a **central difference** over one cell:

$$\frac{\partial f}{\partial x}\bigg|_{x_0} = \frac{f(x_0+\tfrac{\Delta}{2}) - f(x_0-\tfrac{\Delta}{2})}{\Delta} + \frac{\Delta^2}{24}\frac{\partial^3 f}{\partial x^3} + \dots$$

The error term is proportional to Δ², so the scheme is **second-order accurate**: halving the cell size cuts the error by four. The catch is that a central difference *at* x₀ needs samples at x₀ ± Δ/2. If every component lived at the same point, derivatives would be needed between grid points.

Yee's answer is to **stagger the components**. Each component of E sits at the middle of a cell edge, pointing along it. Each component of B sits at the middle of a cell face, pointing through it:

![The Yee cell](figures/yee_cell.png)

| Component | Position (cell units) | Component | Position |
|---|---|---|---|
| E_x | (i+½, j, k) | B_x | (i, j+½, k+½) |
| E_y | (i, j+½, k) | B_y | (i+½, j, k+½) |
| E_z | (i, j, k+½) | B_z | (i+½, j+½, k) |

Each cell (i, j, k) stores all six, in two 3-D textures ([common.glsl](../shaders/common.glsl)).

With this arrangement, every curl component is surrounded by exactly the four samples it needs. B_z, for example, sits at the centre of a face whose four edges carry E_x and E_y:

![Discrete Faraday and Ampère loops](figures/curl_loops.png)

The discrete curl is the **integral form of Maxwell's equations applied to one face**. Faraday's law on the face around B_z reads

$$\Delta^2\,\frac{\partial B_z}{\partial t} = -\Big[E_x\big|_{j} - E_x\big|_{j+1}\Big]\Delta - \Big[E_y\big|_{i+1} - E_y\big|_{i}\Big]\Delta \quad\Longleftrightarrow\quad \frac{\partial B_z}{\partial t} = -\left(\frac{\delta E_y}{\delta x} - \frac{\delta E_x}{\delta y}\right)$$

The left-hand side is the rate of change of flux; the right-hand side is the circulation of E round the edges. Ampère's law works the same way on the *dual* lattice: E_z on an edge is surrounded by a loop of four B samples.

**Why the divergence laws survive.** Sum the discrete Faraday law over the six faces of a cell. Every E edge is shared by two of those faces and appears once with each sign, so the sum is exactly zero. The discrete ∇·B in every cell therefore stays at its initial value (zero), to rounding error, forever. The same holds for Gauss's law for D on the dual cells. The method never produces spurious magnetic charge.

---

## 5. Discretizing time: leapfrog

Time is staggered the same way: **E lives at integer time steps, B at half steps.** Each update uses a central difference in time around the instant where the other field is known:

![Leapfrog time stepping](figures/leapfrog.png)

One time step Δt consists of two explicit updates ([SimulationGrid.cpp](../src/SimulationGrid.cpp), `step()`):

**1. Faraday** ([update_B.comp](../shaders/update_B.comp)):

$$B_x^{n+\frac12}(i,j{+}\tfrac12,k{+}\tfrac12) = B_x^{n-\frac12} - \Delta t\left[\big(E_z^{n}|_{j+1} - E_z^{n}|_{j}\big) - \big(E_y^{n}|_{k+1} - E_y^{n}|_{k}\big)\right]$$

**2. Ampère** ([update_E.comp](../shaders/update_E.comp), lossless case for now):

$$E_x^{n+1}(i{+}\tfrac12,j,k) = E_x^{n} + \frac{\Delta t}{\varepsilon_r}\left[\big(B_z^{n+\frac12}|_{j+\frac12} - B_z^{n+\frac12}|_{j-\frac12}\big) - \big(B_y^{n+\frac12}|_{k+\frac12} - B_y^{n+\frac12}|_{k-\frac12}\big) - J_x^{n+\frac12}\right]$$

and likewise for the other four components. Properties:
- **Explicit.** Every new value depends only on old values of its immediate neighbours. No system of equations is solved, which is why the method maps so well onto a GPU: one thread per cell, millions of cells in parallel.
- **Second order in time**, like the spatial differences.
- **Source currents at the half step.** J is evaluated at t = (n+½)Δt, in double precision on the CPU, and added by a third pass ([apply_sources.comp](../shaders/apply_sources.comp)) that touches only the cells a source reaches.

---

## 6. Conductors and losses: the exponential update

With conductivity, the Ampère update has a loss term −σE. Over one time step, treat curl B − J as constant (it's known at the half step). The equation for each E component is then a linear ODE with an exact solution:

$$\varepsilon_r\frac{dE}{dt} = -\sigma E + S \quad\Longrightarrow\quad
E^{n+1} = e^{-x}\,E^{n} + \frac{\Delta t}{\varepsilon_r}\,\varphi(x)\,S, \qquad x = \frac{\sigma\Delta t}{\varepsilon_r},\quad \varphi(x) = \frac{1-e^{-x}}{x}$$

EM_Lab uses this **exponential integrator** (`ca = exp(-x)`, `cb = dtEps * phi(x)` in [update_E.comp](../shaders/update_E.comp)). Many FDTD codes use the Crank–Nicolson form instead, with decay factor (1 − x/2)/(1 + x/2). The two agree for small loss but differ completely inside a metal:

![Exponential vs Crank–Nicolson decay factor](figures/loss_update.png)

For metal (σ = 100, x = 50) the exponential factor is e⁻⁵⁰ ≈ 0: the field inside is wiped out every step, as it should be. The Crank–Nicolson factor would be −0.92: the field would flip sign every step and ring. The exponential form is unconditionally stable for any σ, so metal can be represented simply as a very conductive material.

**What this means for currents in metal.** The solver has no separate "current" variable. Inside metal, E is driven to zero. Just outside, Ampère's law makes the jump in tangential H equal the surface current. The current *is* the circulation of B around the conductor, which is exactly how the instruments measure it (§12).

---

## 7. Stability and numerical dispersion

An explicit scheme is only stable if the time step is small enough. To find the limit, insert a plane wave E, B ∝ e^{j(ωt − **k**·**x**)} into the update equations. A central difference turns each derivative into a sine:

$$\frac{\partial}{\partial t}\to \frac{2j}{\Delta t}\sin\frac{\omega\Delta t}{2}, \qquad \frac{\partial}{\partial x}\to -\frac{2j}{\Delta}\sin\frac{k_x\Delta}{2}$$

This gives the **numerical dispersion relation** of the Yee scheme (vacuum, c = 1):

$$\left[\frac{1}{c\,\Delta t}\sin\frac{\omega\Delta t}{2}\right]^2 = \sum_{i=x,y,z}\left[\frac{1}{\Delta}\sin\frac{k_i\Delta}{2}\right]^2$$

As Δ, Δt → 0, the sines become their arguments and this reduces to ω² = c²|**k**|², the exact one.

**Stability (the Courant–Friedrichs–Lewy condition).** The right-hand side can reach 3/Δ² (k_i = π/Δ along all three axes). The left-hand side can't exceed 1/(cΔt)². For every k to give a real ω, the time step must satisfy

$$S = \frac{c\,\Delta t}{\Delta} \le \frac{1}{\sqrt 3} \approx 0.577$$

EM_Lab uses the **Courant number S = 0.5** (`GridConfig::courant`), with a hard cap just below 1/√3. Physically, information on the grid can't travel faster than one cell per step in any direction.

**Numerical dispersion.** Solving the relation for k at a given ω shows that waves on the grid travel slightly *slower* than c. The error depends on how many cells resolve a wavelength, and on direction:

![Numerical dispersion vs resolution](figures/dispersion.png)

At 10 cells per wavelength along an axis the error is about −1.3%; at 20 it is −0.3%. It falls as 1/N², the second-order convergence. The error is largest along the grid axes and smallest along the body diagonal: the grid is slightly **anisotropic**. Over many wavelengths these phase errors accumulate: a wave that has crossed 20 wavelengths at 20 cells/λ lags by about 0.06 wavelength. That is the reason behind the guidance in [SCRIPTING.md §9](SCRIPTING.md#9-accuracy-guidelines): use at least 12–16 cells per wavelength in the densest material (λ/√ε_r), and 30–40 for accurate impedances.

---

## 8. Materials on the grid

Geometry is described **by voxels**: each cell holds one material (σ, ε_r), filled when its centre lies inside a shape. A curved surface becomes a staircase:

![Staircasing and edge-averaged materials](figures/staircase.png)

But the update coefficients aren't needed at cell centres; they're needed on the **edges**, where E lives. Each edge takes the **average of the four cells that share it** (precomputed on upload and stored as half floats, [SimulationGrid.cpp](../src/SimulationGrid.cpp)). This has two good effects:
- **Metals conduct on every face.** An edge lying on the surface of a metal block averages two metal cells and two dielectric cells (σ = 50): still a near-perfect conductor. So tangential E vanishes on every face of the block, symmetrically. Without averaging, the surface would sit half a cell off on some faces.
- **Interfaces get the averaged permittivity**, the standard first-order treatment of a dielectric boundary.

**Metals.** Ordinary `"metal"` is σ = 100. That is effectively perfect for fields, but on an edge with only one metal cell of four (the corner of a 1×1-cell rod) σ drops to 25. A long thin rod then has noticeable series resistance. Sheets (`sheet{}`), thin wires, `coax{}` conductors and `"pec"` bypass this: their edges get the largest conductivity the edge texture holds, σ = 6×10⁴ (`kPerfectEdgeSigma`), a perfect electric conductor (PEC) for all practical purposes.

**The skin effect isn't resolved.** In copper at 1 GHz the skin depth is about 2 µm; a cell is millimetres. A metal cell therefore acts as a perfect reflector, and current flows as a surface current on the cell faces. Ohmic loss in good conductors is essentially absent. To study loss, use a conductivity whose skin depth spans a few cells (σ ≈ 0.1–10 normalized).

---

## 9. Wires thinner than a cell

Real antenna wires are far thinner than a cell. A wire made of metal cells would be a fat 1×1-cell rod, electrically about 0.3 cells in radius. It would resonate near 0.42 λ instead of 0.48 λ and have the wrong impedance.

EM_Lab uses the **Umashankar–Taflove sub-cell model**. The wire runs along a line of E edges, which are made perfectly conducting. Near a thin wire the fields vary as 1/r, which a grid with one sample per cell can't follow:

![Thin-wire sub-cell model](figures/thin_wire.png)

The model puts that 1/r variation back into Faraday's law for the faces touching the wire. The B sample circling the wire sits at r = Δ/2. If B ∝ 1/r, the flux through the face between the wire surface (r = a) and the next node (r = Δ) is

$$\Phi = \int_a^{\Delta} B(r)\,\Delta\,dr = B\!\left(\tfrac{\Delta}{2}\right)\frac{\Delta}{2}\,\Delta\,\ln\frac{\Delta}{a}$$

The plain grid assumes Φ = BΔ². Matching the two gives a factor **2 / ln(Δ/a)** on the axial-E term in the update of each B component circling the wire (`uWireCoef` in [update_B.comp](../shaders/update_B.comp)). The factor equals 1 for a = e⁻²Δ ≈ 0.135 Δ: that is the plain grid's own equivalent radius. For a thinner wire it is less than 1, which raises the wire's inductance per unit length correctly.

Two more corrections make thin wires accurate:
- **End correction.** The lattice node at a free end holds too much charge, which made wires act about one cell longer. Free ends are built one cell short.
- **Junctions.** A wire end that touches another wire or a metal cell is joined to it and isn't shortened.

Measured accuracy is in [SCRIPTING.md](SCRIPTING.md#real-antennas-thin-wires-feeds-and-ports): for example, a 0.475 λ dipole at 40 cells/λ gives 62.9 − j37 Ω and 2.11 dBi, against 63.0 − j11 Ω and 2.12 dBi from induced-EMF theory.

---

## 10. Sources and feeds

**Impressed currents.** Every source is a current density added to Ampère's law:

$$\mathbf{J}_s(\mathbf{x},t) = \hat{\mathbf{p}}\;A\;w(\mathbf{x})\;s(t)$$

Here p̂ is the polarization, A the amplitude, w(**x**) a soft box footprint (a flat top with Gaussian edges, evaluated at each staggered E position), and s(t) the waveform.
- **Continuous wave:** s(t) = r(t)·sin(ωt + φ). The ramp r(t) is the C²-smooth "smootherstep" 10u³ − 15u⁴ + 6u⁵ over a few periods. A sudden switch-on would add a DC component and a broad spectrum.
- **Gaussian pulse:** s(t) = exp(−((t − t₀)/τ)²)·sin(ω(t − t₀) + φ), for broadband runs (frequency sweeps, radar).

These sources are **soft**: they add current but don't fix the field, so waves pass through them. A **plane wave** is a uniform current sheet across the domain. A **one-way** plane wave is two sheets λ/4 apart, the second delayed by a quarter period, so their radiation cancels on one side. A **Hertzian dipole** is a point current; an `emitter{}` with circular polarization is two crossed point dipoles 90° apart in phase.

**Antenna feeds.** A real transmitter is an EMF V_s behind an internal resistance R_s. In the grid, the feed is the antenna's gap edge, written as the **Norton equivalent** of that source: a conductance 1/R_s in parallel with a current V_s/R_s.

![Lumped feed](figures/feed.png)

Both go straight into the Ampère update of the gap edge, as an edge conductivity σ_g = η₀/R_s (normalized) and an impressed current density −σ_g V_s. With the antenna disconnected, the gap's E·Δ settles at V_s, the open-circuit voltage. With the antenna connected, the gap carries the current the antenna draws. A matched load is the same element with V_s = 0, a pure resistor.

**Ports.** Every feed is also a measurement port:
- **Voltage:** V = E·Δ across the gap.
- **Current:** I = ∮**H**·d**l** around the gap: the loop of four B samples circling the gap edge, i.e. the discrete Ampère law.
- **Impedance:** Z = V/I from their complex amplitudes (§12), in ohms after multiplying by η₀.

---

## 11. The boundary: an absorbing layer

The grid is finite, but radiation should leave as if into infinite space. The domain is therefore wrapped in a **16-cell absorbing layer**, backed by a perfectly conducting wall (E = 0 beyond the last cell):

![The computational domain](figures/domain.png)

In the layer, both the electric conductivity σ and a **magnetic conductivity** σ_m (a loss term −σ_m B in Faraday's law, present only there) rise gradually toward the wall. Choosing them equal (in SI, σ_m/μ₀ = σ/ε₀) makes the layer's wave impedance identical to free space at every frequency:

$$\eta_{layer} = \sqrt{\frac{j\omega\mu_0 + \sigma_m}{j\omega\varepsilon_0 + \sigma}} = \sqrt{\frac{\mu_0}{\varepsilon_0}} = \eta_0$$

A wave at **normal incidence** therefore enters the layer without reflection. It then decays as e^{−∫σ dx} (normalized units), reflects off the wall, and decays again on the way out. With the profile used:

![Absorbing-layer conductivity profile](figures/pml_profile.png)

the round-trip reflection at normal incidence is about 6 × 10⁻⁷ (−124 dB). The conductivity is graded rather than abrupt because a sudden jump in σ reflects on the grid even when the impedances match. In the edges and corners of the domain the contributions from each axis add.

**What this layer isn't.** It's an isotropic, impedance-matched absorber, not Bérenger's split-field perfectly matched layer (PML) or its convolutional (CPML) successors. Those are anisotropic and reflectionless at every angle of incidence in the continuum limit. Here, at oblique incidence the wave refracts into the lossy layer and part of it reflects. The reflection grows toward grazing incidence, and evanescent near fields touching the layer are absorbed poorly. In practice, keep sources and objects at least λ/2 from the layer (the app warns otherwise), so the waves reaching it are outgoing and close to normal.

---

## 12. From fields to engineering quantities

The solver produces time-domain fields. Antenna engineering needs frequency-domain quantities.

**Complex amplitudes (phasors).** A field at frequency ω, F(t) = Re{A e^{jωt}}, satisfies

$$2F(t)\,e^{-j\omega t} = A + A^{*}e^{-2j\omega t}$$

Averaging the left side over time removes the 2ω term and leaves A. EM_Lab does this on the GPU every step with **two cascaded exponential moving averages**, each with time constant τ/2. One stage would leave a ripple of order 1/(2ωτ) (about 2%); two leave about 1/(ωτ)² (about 0.2%), with τ = 4 periods by default. The filter keeps tracking when the sources change, which is what allows live beam steering. E and B are sampled half a step apart; the phase factors for both instants come from the CPU in double precision.

**Power.** The Poynting vector is **S** = **E** × **B** (normalized units). Integrated over a plane or a closed box it gives power flow, radiated power, or (with a minus sign) absorbed power.

**Ports.** Z = V/I, Γ = (Z − R_s)/(Z + R_s), VSWR = (1 + |Γ|)/(1 − |Γ|), and the accepted power ½Re{V I*}. These come from the gap's complex amplitudes (§10). For a broadband sweep, the gap's V(t) and I(t) are recorded and Fourier-transformed at many frequencies; Z(f) = V(f)/I(f) doesn't depend on the pulse spectrum.

**Far field (near-to-far-field transform).** The radiation pattern can't be read off a grid a few wavelengths across. EM_Lab uses the **equivalence principle**: the tangential fields on a closed "Huygens" box around the antenna define equivalent surface currents (dashed box in the domain figure)

$$\mathbf{J}_s = \hat{\mathbf{n}}\times\mathbf{H}, \qquad \mathbf{M}_s = -\hat{\mathbf{n}}\times\mathbf{E}$$

These radiate exactly the same field outside the box as the antenna does. Their far field follows from the radiation integrals

$$\mathbf{N}(\hat{\mathbf{r}}) = \oint \mathbf{J}_s\,e^{jk\hat{\mathbf{r}}\cdot\mathbf{r}'}dA', \qquad \mathbf{L}(\hat{\mathbf{r}}) = \oint \mathbf{M}_s\,e^{jk\hat{\mathbf{r}}\cdot\mathbf{r}'}dA'$$

$$E_\theta \propto -(L_\phi + \eta_0 N_\theta), \qquad E_\phi \propto (L_\theta - \eta_0 N_\phi)$$

evaluated over a grid of directions on the GPU ([ntff_accumulate.comp](../shaders/ntff_accumulate.comp), [ntff_pattern.comp](../shaders/ntff_pattern.comp), [ntff_reduce.comp](../shaders/ntff_reduce.comp)). That gives the pattern, the directivity D = 4πU/P_rad, the beamwidths and the front/back ratio. The box must enclose every source and every object that carries current. A ground plane cut by the box is incomplete, which is why ground plates have to fit inside it.

**Transmission lines.** `coax{}` integrates **E** across the gap and **H** around the conductors at every cell along the cable. It fits the two-wave model V(t) = A e^{−jβt} + B e^{jβt}, using the lattice's own propagation constant sin(β/2) = √ε_r sin(ωΔt/2)/Δt, to get Γ, VSWR and the terminating impedance.

---

## 13. Assumptions and simplifications

| Assumption or simplification | Where | Consequence |
|---|---|---|
| Macroscopic, linear media | §1 | No nonlinear materials (no harmonics, saturation or breakdown). The overall field scale is arbitrary and is set after the run. |
| Isotropic, non-dispersive ε and σ | §1 | One ε_r and σ per cell, valid at all frequencies. Fine for a narrow band; broadband runs in dispersive materials (water, tissue, plasmas, metals at optical frequencies) aren't modelled. |
| Non-magnetic (μ_r = 1) | §1 | No ferrites, magnetic absorbers or chokes. |
| Central differences on a uniform cubic grid | §4 | Second-order accuracy; one cell size everywhere, so fine features force a fine grid everywhere. |
| Voxelized geometry | §8 | Curved and slanted surfaces are staircased. Features thinner than a cell vanish unless they're sheets or thin wires. |
| Edge-averaged materials | §8 | Interfaces are first-order accurate. Metal surfaces sit on lattice planes. |
| Metals as high σ or as PEC edges | §6, §8 | No skin effect, so practically no ohmic loss in good conductors. |
| Sub-cell thin wires along x, y or z | §9 | Accurate radius-dependent wires, but only axis-aligned, perfectly conducting, and at least a couple of cells from other conductors. |
| Lumped feeds in a one-cell gap | §10 | The feed region is one cell; a real feed's geometry and parasitics are approximated. |
| Isotropic matched absorbing layer | §11 | Reflectionless at normal incidence; oblique and evanescent waves reflect somewhat. |
| Single-frequency DFT per run (CW) | §12 | Patterns and impedances are at one frequency per run, except port sweeps with a pulse. |
| Float32 fields, float16 edge materials | §4, §8 | Roundoff near 10⁻⁷ of the peak field limits the dynamic range to roughly 120–140 dB. |

---

## 14. Limitations

**Resolution and run time.**
- The cell must resolve both the shortest wavelength (in the densest material) and the smallest geometric feature.
- The time step is tied to the cell size by the CFL limit, Δt ≤ Δ/(c√3). Halving the cell multiplies the number of cells by 8 and the number of steps by 2: **16× the work**.
- Memory is about 60 bytes per cell: an 8-million-cell scene needs about 0.5 GB of GPU memory.
- Electrically large problems (many wavelengths in each direction) and multiscale problems (a millimetre feature on a metre-scale structure) are expensive.

**Accuracy limits.**
- **Numerical dispersion** (§7) makes waves slightly slow and slightly direction-dependent. The phase error accumulates over distance.
- **Staircasing** shifts resonances of curved structures. A sphere's surface is a staircase.
- **Impedance** near resonance is resolution-sensitive: resonance lands about 1% long at 40 cells/λ and about 3% at 20 cells/λ.
- **Edge singularities** of fields at metal edges are averaged over a cell.

**Steady state takes time.** CW results need the start-up transient to leave the domain, typically 10–20 periods. High-Q structures (patch antennas, cavities, resonant feeds) ring much longer. A pulse run with a sweep needs the ring-down to finish.

**Absorbing boundary.** Reflection at oblique and grazing incidence, and for evanescent fields, means objects should stay about λ/2 from the layer. Truly infinite structures (an infinite ground plane, a waveguide running out of the domain) can be run into the layer, but then can't be enclosed by the far-field box.

**Physics outside the model.**
- Magnetic and dispersive materials.
- Anisotropic media (crystals, ferrites, magnetized plasmas).
- Nonlinear materials.
- Finite-conductivity skin effect in good conductors.
- Moving objects (no Doppler).
- Quantum and thermal effects.
- Radiation pressure and other mechanical feedback.

**Not built in.**
- **Total-field/scattered-field** formulation: radar cross-section isn't computed directly.
- **Non-uniform or conformal meshing**: no local refinement, no conformal treatment of curved metal.
- **Periodic and Floquet boundaries**: no infinite arrays or metamaterial unit cells.
- **More than one far-field frequency** per run.
- **Lumped L and C** elements and matching networks; only resistive feeds and loads.

---

## 15. Where it is in the code

| Step | File |
|---|---|
| Field layout, normalized units, absorber profile, φ(x) | [shaders/common.glsl](../shaders/common.glsl) |
| Faraday update, magnetic loss in the absorber, thin-wire factors | [shaders/update_B.comp](../shaders/update_B.comp) |
| Ampère update, conduction loss, exponential integrator | [shaders/update_E.comp](../shaders/update_E.comp) |
| Impressed source currents | [shaders/apply_sources.comp](../shaders/apply_sources.comp) |
| Time stepping, Courant number, source waveforms, edge materials | [src/SimulationGrid.cpp](../src/SimulationGrid.cpp) |
| Voxelization, feeds, thin wires, sheets, coax | [src/Environment.cpp](../src/Environment.cpp), [src/ScriptEngine.cpp](../src/ScriptEngine.cpp) |
| Ports and sweeps | [src/Ports.cpp](../src/Ports.cpp), [shaders/port_accumulate.comp](../shaders/port_accumulate.comp) |
| Far field (NTFF) | [src/FarField.cpp](../src/FarField.cpp), `shaders/ntff_*.comp` |
| Probes and Poynting flux | [src/FieldAnalyzer.cpp](../src/FieldAnalyzer.cpp), [shaders/probe_gather.comp](../shaders/probe_gather.comp), [shaders/poynting_flux.comp](../shaders/poynting_flux.comp) |
| Coax cable monitor | [src/Coax.cpp](../src/Coax.cpp), [shaders/line_accumulate.comp](../shaders/line_accumulate.comp) |

The figures in this document are generated by [figures/make_figures.py](figures/make_figures.py).

---

## 16. References

1. K. S. Yee, "Numerical solution of initial boundary value problems involving Maxwell's equations in isotropic media," *IEEE Trans. Antennas Propag.*, vol. 14, no. 3, pp. 302–307, 1966.
2. A. Taflove and S. C. Hagness, *Computational Electrodynamics: The Finite-Difference Time-Domain Method*, 3rd ed., Artech House, 2005.
3. K. R. Umashankar, A. Taflove and B. Beker, "Calculation and experimental validation of induced currents on coupled wires in an arbitrary shaped cavity," *IEEE Trans. Antennas Propag.*, vol. 35, no. 11, pp. 1248–1257, 1987.
4. J.-P. Bérenger, "A perfectly matched layer for the absorption of electromagnetic waves," *J. Comput. Phys.*, vol. 114, pp. 185–200, 1994.
5. C. A. Balanis, *Antenna Theory: Analysis and Design*, 4th ed., Wiley, 2016 (equivalence principle and radiation integrals, ch. 3 and 12).
