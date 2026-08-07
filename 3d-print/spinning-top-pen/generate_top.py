#!/usr/bin/env python3
"""
Parametric generator for a pen-gripping spinning top (STL, binary).

The top is a flywheel disc with a central hub that grips an ordinary pen or
marker by its barrel. The pen's nose sticks out below the disc, so the nib
becomes the pivot: spin it on paper and it draws a spirograph-ish pattern.

The pen is held by two features working together:

  * a long straight bore with 6 shallow ribs, which keeps the barrel coaxial
    over ~35 mm and provides the friction that stops it dropping out; and
  * a seating edge near the bottom, a step down to a hole ~1.5 mm smaller than
    the barrel. The pen's conical nose lands on that circular edge, which
    centres it exactly and sets how far the nib protrudes.

Note this cannot be done with two tapered collars: a rigid bore only ever
touches a straight barrel at one ring, because anything the barrel passes
through it does not contact. The seat has to bear on the nose cone instead.

Geometry is built as a surface of revolution of a single closed meridian
polygon, with optional n-fold radial modulation per profile vertex (grip ribs
inside the bore, decorative/grip flutes on the rim). Because the bore runs all
the way through, the resulting mesh is a closed torus-topology surface - no end
caps needed, and it is watertight by construction. The script verifies that
(every edge used exactly twice, in opposite directions) before writing.

No third-party dependencies; standard library only.

    python3 generate_top.py --all
    python3 generate_top.py --pen-d 10.8 -o my_top.stl
"""

from __future__ import annotations

import argparse
import math
import os
import struct
import sys
from dataclasses import dataclass, replace

PLA_DENSITY = 1.24e-3  # g/mm^3


# --------------------------------------------------------------------------
# parameters
# --------------------------------------------------------------------------

@dataclass
class Params:
    # --- pen grip -------------------------------------------------------
    pen_d: float = 11.5       # measured barrel diameter of your pen
    clearance: float = 0.35   # bore valley diameter = pen_d + clearance
    n_ribs: int = 6           # grip ribs running the length of the bore
    rib_h: float = 0.30       # rib crests stand this far proud of the valley,
                              # so crest dia = pen_d - 0.25: a light press fit
    seat_drop: float = 1.5    # seat hole dia = pen_d - seat_drop
    seat_z: float = 2.0       # height of the seating edge above the base
    hub_len: float = 40.0     # overall height of the hub
    hub_wall: float = 3.2     # wall thickness around the bore
    lead_in: float = 1.5      # radial flare of the funnel at the bore mouth

    # --- flywheel -------------------------------------------------------
    disc_od: float = 56.0     # outside diameter of the rim
    rim_width: float = 4.0    # radial thickness of the heavy rim
    web_t: float = 2.6        # thickness of the 45 deg web joining hub to rim
    n_flutes: int = 24        # scallops around the rim
    flute_h: float = 0.6

    # --- misc -----------------------------------------------------------
    chamfer: float = 1.5
    base_z: float = 1.0       # where the web meets the hub
    n_ang: int = 240          # angular segments (must divide by ribs & flutes)


# Preset barrel diameters. Measure your own pen with calipers - these are
# typical values and vary between models.
VARIANTS = {
    "8.0mm":  dict(pen_d=8.0),   # BIC Cristal and similar slim ballpoints
    "9.5mm":  dict(pen_d=9.5),   # slim gel pens
    "11.5mm": dict(pen_d=11.5),  # Sharpie Fine, most gripped gel/rollerballs
    "13.0mm": dict(pen_d=13.0),  # chunky barrels and paint markers
    "16.5mm": dict(pen_d=16.5),  # whiteboard / chisel-tip markers
}


# --------------------------------------------------------------------------
# meridian profile
# --------------------------------------------------------------------------

@dataclass
class PV:
    """One vertex of the meridian polygon, in (radius, height)."""
    r: float
    z: float
    amp: float = 0.0  # radial modulation amplitude; negative = into the solid
    n: int = 0        # number of lobes; 0 disables modulation


def build_profile(p: Params) -> list[PV]:
    """Closed meridian loop, walked bore-up / top-out / outside-down / base-in."""
    bore_r = (p.pen_d + p.clearance) / 2.0   # valley radius of the ribbed bore
    seat_r = (p.pen_d - p.seat_drop) / 2.0   # the pen's nose lands on this edge
    hub_r = bore_r + p.hub_wall
    hub_top = p.hub_len
    r_out = p.disc_od / 2.0
    rim_in = r_out - p.rim_width

    # the web is a constant-thickness 45 deg cone from hub to rim
    web_bot_rim = p.base_z + (rim_in - hub_r)
    web_top_hub = p.base_z + p.web_t * math.sqrt(2.0)
    rim_top = web_bot_rim + p.web_t * math.sqrt(2.0)

    if rim_in <= hub_r + 2.0:
        raise ValueError("disc_od too small for this hub")
    if hub_top <= web_top_hub + 8.0:
        raise ValueError("hub_len too short to grip the barrel")
    if seat_r <= 1.0 or p.seat_drop <= 0.5:
        raise ValueError("seat_drop leaves no seating edge")
    if hub_r - 1.0 <= bore_r + p.lead_in:
        raise ValueError("lead_in too large for hub_wall")

    rib = dict(amp=-p.rib_h, n=p.n_ribs)
    flute = dict(amp=-p.flute_h, n=p.n_flutes)

    return [
        # ---- bore, bottom to top -------------------------------------
        PV(seat_r, 0.0),                          # nose clearance hole
        PV(seat_r, p.seat_z),                     # <-- the seating edge
        PV(bore_r, p.seat_z, **rib),              # step out into the grip bore
        PV(bore_r, hub_top - 2.0, **rib),         # ribbed bore, full length
        PV(bore_r + p.lead_in, hub_top),          # funnel for easy insertion

        # ---- top face of the hub, outwards ---------------------------
        PV(hub_r - 1.0, hub_top),
        PV(hub_r, hub_top - 1.0),                 # chamfer

        # ---- hub outside, downwards ----------------------------------
        PV(hub_r, web_top_hub),

        # ---- top of the web, outwards and up -------------------------
        PV(rim_in, rim_top),

        # ---- rim top face, outwards ----------------------------------
        PV(r_out - p.chamfer, rim_top),
        PV(r_out, rim_top - p.chamfer, **flute),

        # ---- rim outside, downwards ----------------------------------
        PV(r_out, p.chamfer, **flute),
        PV(r_out - p.chamfer, 0.0),               # raises the outer edge off
                                                  # the paper for lean clearance
        # ---- rim underside, inwards ----------------------------------
        PV(rim_in, 0.0),

        # ---- cavity wall, upwards ------------------------------------
        PV(rim_in, web_bot_rim),

        # ---- underside of the web, inwards and down ------------------
        PV(hub_r, p.base_z),
        PV(hub_r, 0.0),
        # closing edge runs back along the hub's base annulus to vertex 0
    ]


# --------------------------------------------------------------------------
# revolve
# --------------------------------------------------------------------------

def revolve(profile: list[PV], n_ang: int):
    """Sweep the meridian loop around Z. Returns (vertices, triangles)."""
    verts: list[tuple[float, float, float]] = []
    for pv in profile:
        for j in range(n_ang):
            th = 2.0 * math.pi * j / n_ang
            r = pv.r
            if pv.n and pv.amp:
                r += pv.amp * 0.5 * (1.0 + math.cos(pv.n * th))
            verts.append((r * math.cos(th), r * math.sin(th), pv.z))

    n_p = len(profile)
    tris: list[tuple[int, int, int]] = []
    for i in range(n_p):
        i2 = (i + 1) % n_p
        for j in range(n_ang):
            j2 = (j + 1) % n_ang
            a = i * n_ang + j
            b = i2 * n_ang + j
            c = i2 * n_ang + j2
            d = i * n_ang + j2
            tris.append((a, b, c))
            tris.append((a, c, d))

    if signed_volume(verts, tris) < 0.0:
        tris = [(a, c, b) for (a, b, c) in tris]
    return verts, tris


def signed_volume(verts, tris) -> float:
    total = 0.0
    for a, b, c in tris:
        ax, ay, az = verts[a]
        bx, by, bz = verts[b]
        cx, cy, cz = verts[c]
        total += (ax * (by * cz - bz * cy)
                  - ay * (bx * cz - bz * cx)
                  + az * (bx * cy - by * cx))
    return total / 6.0


def check_manifold(tris) -> None:
    """Every directed edge must appear exactly once (=> closed, orientable)."""
    seen = set()
    for a, b, c in tris:
        for e in ((a, b), (b, c), (c, a)):
            if e in seen:
                raise AssertionError(f"duplicate directed edge {e}")
            seen.add(e)
    for a, b in seen:
        if (b, a) not in seen:
            raise AssertionError(f"boundary edge {(a, b)} - mesh is not closed")


# --------------------------------------------------------------------------
# STL
# --------------------------------------------------------------------------

def write_stl(path: str, verts, tris, header: str) -> None:
    with open(path, "wb") as fh:
        fh.write(header.encode("ascii", "replace")[:80].ljust(80, b"\0"))
        fh.write(struct.pack("<I", len(tris)))
        for a, b, c in tris:
            ax, ay, az = verts[a]
            bx, by, bz = verts[b]
            cx, cy, cz = verts[c]
            ux, uy, uz = bx - ax, by - ay, bz - az
            vx, vy, vz = cx - ax, cy - ay, cz - az
            nx = uy * vz - uz * vy
            ny = uz * vx - ux * vz
            nz = ux * vy - uy * vx
            m = math.sqrt(nx * nx + ny * ny + nz * nz)
            if m > 0.0:
                nx, ny, nz = nx / m, ny / m, nz / m
            fh.write(struct.pack("<12fH", nx, ny, nz,
                                 ax, ay, az, bx, by, bz, cx, cy, cz, 0))


# --------------------------------------------------------------------------
# driver
# --------------------------------------------------------------------------

def make(p: Params, path: str) -> None:
    name = f"{p.pen_d:.1f}mm"
    for n in (p.n_ribs, p.n_flutes):
        if n and p.n_ang % n:
            raise ValueError(f"n_ang ({p.n_ang}) must be a multiple of {n}")

    profile = build_profile(p)
    for i, pv in enumerate(profile):
        nxt = profile[(i + 1) % len(profile)]
        if abs(pv.r - nxt.r) < 1e-9 and abs(pv.z - nxt.z) < 1e-9:
            raise ValueError(f"degenerate profile edge at index {i}")

    verts, tris = revolve(profile, p.n_ang)
    check_manifold(tris)

    vol = signed_volume(verts, tris)
    height = max(v[2] for v in verts)
    write_stl(path, verts, tris, f"spinning-top-pen {name}")

    print(f"{name:<8s} -> {path}")
    print(f"  barrel {p.pen_d:.1f} mm  |  bore {p.pen_d + p.clearance:.2f} mm "
          f"valley / {p.pen_d + p.clearance - 2 * p.rib_h:.2f} mm at the ribs  |  "
          f"seat hole {p.pen_d - p.seat_drop:.1f} mm")
    print(f"  disc {p.disc_od:.0f} mm  |  height {height:.1f} mm  |  "
          f"{len(tris)} tris, {os.path.getsize(path) / 1024:.0f} kB, "
          f"{vol / 1000:.1f} cm3 (~{vol * PLA_DENSITY:.0f} g solid PLA)")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--all", action="store_true",
                    help="write every preset variant into --outdir")
    ap.add_argument("--variant", choices=sorted(VARIANTS), default="11.5mm")
    ap.add_argument("--outdir", default="stl")
    ap.add_argument("-o", "--output", help="explicit output path (single file)")

    d = Params()
    for f in ("pen_d", "clearance", "rib_h", "seat_drop", "seat_z", "hub_len",
              "hub_wall", "lead_in", "disc_od", "rim_width", "web_t", "flute_h"):
        ap.add_argument(f"--{f.replace('_', '-')}", type=float,
                        default=None, help=f"default {getattr(d, f)}")
    for f in ("n_ribs", "n_flutes", "n_ang"):
        ap.add_argument(f"--{f.replace('_', '-')}", type=int,
                        default=None, help=f"default {getattr(d, f)}")
    args = ap.parse_args(argv)

    overrides = {k: v for k, v in vars(args).items()
                 if v is not None and hasattr(d, k)}

    if args.all:
        os.makedirs(args.outdir, exist_ok=True)
        for name, preset in VARIANTS.items():
            p = replace(Params(), **{**preset, **overrides})
            make(p, os.path.join(args.outdir, f"spinning-top-pen-{name}.stl"))
        return 0

    p = replace(Params(), **{**VARIANTS[args.variant], **overrides})
    out = args.output or os.path.join(args.outdir,
                                      f"spinning-top-pen-{args.variant}.stl")
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    make(p, out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
