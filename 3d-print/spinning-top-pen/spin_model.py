#!/usr/bin/env python3
"""
Spin-time model for the pen top, used to choose the flywheel geometry.

Exact mass properties come from the meridian polygon in generate_top.py; the
top is then spun down under two braking torques and stopped when it can no
longer stay upright.

  tip friction   tau_f = mu * M * g * a          (a = nib contact radius)
  air drag       tau_a = 0.5 * C * rho * w^2 * R^5,  C = 3.87/sqrt(Re) per face
  topple         w_crit = 2*sqrt(M*g*h*I1)/I3    (sleeping-top condition)

Two consequences drive the design:

  * Mass very nearly cancels in the friction term - I = M k^2 and tau_f ~ M -
    so what matters is the radius of gyration k, not how heavy it is. Extra
    mass only helps against air drag, which does not scale with weight.
  * Air drag goes as R^5 while stored momentum goes as k^2, so radius has a
    genuine optimum rather than being better without limit.

The coefficients mu, a and C are estimates, so treat the absolute seconds as
indicative. The *shape* of the optimum is robust: it comes from the exponents,
not from the constants.

    python3 spin_model.py            # sweep and report the optimum
    python3 spin_model.py --nib 0.5  # ballpoint instead of a felt tip
"""

from __future__ import annotations

import argparse
import math
from dataclasses import replace

from generate_top import Params, build_profile

G = 9.81
RHO_PLA = 1.24e-6      # kg/mm^3
RHO_AIR = 1.2e-9       # kg/mm^3
NU_AIR = 15.0          # mm^2/s

# reference pen: mass, barrel length, and how far the nib sits below the disc
PEN_M = 0.010          # kg
PEN_LEN = 140.0        # mm
NIB_DROP = 14.1        # mm below z=0, set by the seat and the nose cone

# 5-point Gauss-Legendre on [0,1] - exact for the degree-5 integrands below
_GL = [(0.046910077, 0.118463443), (0.230765345, 0.239314335),
       (0.500000000, 0.284444444), (0.769234655, 0.239314335),
       (0.953089923, 0.118463443)]


def mass_props(prof):
    """(V, z_com, Izz/rho, Ixx_about_origin/rho) for the solid of revolution."""
    v = mz = i3 = ix = 0.0
    n = len(prof)
    for i in range(n):
        a, b = prof[i], prof[(i + 1) % n]
        dz = b.z - a.z
        if abs(dz) < 1e-12:
            continue
        for t, wt in _GL:
            r = a.r + (b.r - a.r) * t
            z = a.z + (b.z - a.z) * t
            v += (r * r / 2) * dz * wt
            mz += (z * r * r / 2) * dz * wt
            i3 += (r ** 4 / 4) * dz * wt
            ix += (z * z * r * r / 2) * dz * wt
    tp = 2 * math.pi
    v, mz, i3, ix = v * tp, mz * tp, i3 * tp, ix * tp
    # transverse second moment about the origin: half the polar term plus z^2
    return abs(v), mz / v, abs(i3), abs(i3) / 2 + abs(ix)


def spin_time(p: Params, mu=0.35, nib_a=1.0, w0=150.0, pen_m=PEN_M):
    """Seconds from launch at w0 rad/s until the top can no longer stay up."""
    prof = build_profile(p)
    v, z_com, i3_r, ix_r = mass_props(prof)

    m_top = v * RHO_PLA
    i3 = i3_r * RHO_PLA                      # kg*mm^2, spin axis
    ix_top = ix_r * RHO_PLA                  # about the origin (base plane)

    # the pen: a slender rod on the axis, from the nib upwards
    pen_com = -NIB_DROP + PEN_LEN / 2
    ix_pen = pen_m * (PEN_LEN ** 2 / 12 + pen_com ** 2)
    i3_pen = pen_m * (p.pen_d / 2) ** 2 / 2

    m = m_top + pen_m
    i3 += i3_pen
    z_com = (m_top * z_com + pen_m * pen_com) / m
    h = z_com + NIB_DROP                     # CoM height above the contact point

    # transverse moment about the pivot
    ix = (ix_top + ix_pen) - m * z_com ** 2 + m * h ** 2

    # SI for the dynamics
    i3_si, ix_si = i3 * 1e-6, ix * 1e-6
    a_si, r_si = nib_a * 1e-3, p.disc_od / 2 * 1e-3
    tau_f = mu * m * G * a_si
    w_crit = 2 * math.sqrt(m * G * (h * 1e-3) * ix_si) / i3_si

    def tau_air(w):
        re = max(w * (p.disc_od / 2) ** 2 / NU_AIR, 1.0)
        c = 3.87 / math.sqrt(re)             # laminar disc, both faces
        return 0.5 * c * 1.2 * w * w * r_si ** 5

    # w_crit is where the upright position stops being a stable equilibrium.
    # A real top does not fall over there - it starts precessing at a growing
    # lean, which is what draws the pattern - so report both that point and
    # the point where it has actually run out of momentum.
    w, t, dt = w0, 0.0, 0.005
    t_sleep = None
    while w > 1.0 and t < 900:
        if t_sleep is None and w <= w_crit:
            t_sleep = t
        w -= (tau_f + tau_air(w)) / i3_si * dt
        t += dt
    return t, (t_sleep if t_sleep is not None else 0.0), w_crit, i3_si, m, h


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--mu", type=float, default=0.35, help="nib friction coeff")
    ap.add_argument("--nib", type=float, default=1.0,
                    help="nib contact radius in mm (0.4 ballpoint, 1.5 felt)")
    ap.add_argument("--w0", type=float, default=150.0, help="launch rad/s")
    args = ap.parse_args()

    kw = dict(mu=args.mu, nib_a=args.nib, w0=args.w0)
    print(f"mu={args.mu}  nib radius={args.nib} mm  launch={args.w0} rad/s "
          f"({args.w0 * 9.55:.0f} rpm)\n")

    print(f"{'disc':>5} {'rim':>5} {'web':>5} {'hub':>4} | {'mass':>5} {'k':>5} "
          f"{'upright':>8} {'total':>7} {'lean':>5} {'air':>5}")
    print(f"{'mm':>5} {'mm':>5} {'mm':>5} {'mm':>4} | {'g':>5} {'mm':>5} "
          f"{'s':>8} {'s':>7} {'deg':>5} {'%':>5}")

    ods = (56, 64, 70, 76, 84, 92, 100, 110, 120, 132)
    rows = []
    for od in ods:
        for rw in (3.0, 4.0, 5.5):
            for wt in (2.0, 2.6):
                for hl in (32.0, 40.0):
                    p = replace(Params(), disc_od=float(od), rim_width=rw,
                                web_t=wt, hub_len=hl)
                    try:
                        prof = build_profile(p)
                    except ValueError:
                        continue
                    t, t_sleep, wc, i3, m, h = spin_time(p, **kw)
                    v = mass_props(prof)[0]
                    mass = v * RHO_PLA
                    k = math.sqrt(i3 / mass * 1e6)
                    lean = math.degrees(math.asin(
                        min(1.0, NIB_DROP / (od / 2 - p.chamfer))))
                    # share of the braking torque that is air drag at launch
                    r_si = od / 2 * 1e-3
                    re = args.w0 * (od / 2) ** 2 / NU_AIR
                    ta = 0.5 * (3.87 / math.sqrt(re)) * 1.2 * args.w0 ** 2 * r_si ** 5
                    tf = args.mu * m * G * args.nib * 1e-3
                    rows.append((t_sleep, t, od, rw, wt, hl, mass * 1000, k,
                                 lean, 100 * ta / (ta + tf)))

    best = max(rows)
    for od in ods:
        sel = [r for r in rows if r[2] == od]
        if not sel:
            continue
        r = max(sel)
        mark = "  <-- best" if r == best else ""
        print(f"{r[2]:5.0f} {r[3]:5.1f} {r[4]:5.1f} {r[5]:4.0f} | {r[6]:5.0f} "
              f"{r[7]:5.1f} {r[0]:8.1f} {r[1]:7.1f} {r[8]:5.0f} {r[9]:5.0f}"
              f"{mark}")

    print("\nupright = spins true; total = still turning but precessing over")
    print("air = share of braking torque from air drag at launch speed")
    ts, t, od, rw, wt, hl, mass, k, lean, air = best
    print(f"\nbest: disc {od:.0f}, rim {rw:.1f}, web {wt:.1f}, hub {hl:.0f}"
          f"  ->  {ts:.0f} s upright / {t:.0f} s total, {mass:.0f} g, "
          f"k={k:.1f} mm, {lean:.0f} deg lean")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
