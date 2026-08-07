#!/usr/bin/env python3
"""Draw a labelled meridian section of the top, for the README.

    python3 make_section_svg.py > docs/section.svg
"""

from __future__ import annotations

import math
import sys
from dataclasses import replace

from generate_top import Params, VARIANTS, build_profile

# a Sharpie-ish reference pen: straight barrel, conical nose down to a 1.8 mm nib
NOSE_LEN = 19.0
NIB_D = 1.8

S = 5.6          # px per mm
PAD = 26
ZLO, ZHI = -20.0, 62.0

INK = "#243447"
BODY = "#93b0d0"
PEN = "#e9c14b"
PEN_INK = "#8a6d20"
NOTE = "#5a6b7d"


def main() -> int:
    p = replace(Params(), **VARIANTS["11.5mm"])
    prof = build_profile(p)
    # draw the rib-crest silhouette, i.e. the tightest part of the bore
    poly = [(v.r + (v.amp if v.n else 0.0), v.z) for v in prof]

    r_out = p.disc_od / 2.0
    seat_d = p.pen_d - p.seat_drop
    h_seat = (seat_d - NIB_D) / (p.pen_d - NIB_D) * NOSE_LEN
    z_nib = p.seat_z - h_seat
    lean = math.degrees(math.asin(min(1.0, -z_nib / (r_out - p.chamfer))))

    w = int(2 * r_out * S + 2 * PAD + 210)
    h = int((ZHI - ZLO) * S + 2 * PAD)
    cx = PAD + 105 + r_out * S

    def X(r): return cx + r * S
    def Y(z): return h - PAD - (z - ZLO) * S

    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
         f'viewBox="0 0 {w} {h}" font-family="system-ui,sans-serif">',
         f'<rect width="{w}" height="{h}" fill="#fdfdfb"/>']

    def text(x, y, s, size=11, anchor="start", fill=NOTE, weight="normal"):
        o.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" '
                 f'text-anchor="{anchor}" fill="{fill}" '
                 f'font-weight="{weight}">{s}</text>')

    def leader(r, z, tx, ty, label):
        o.append(f'<path d="M{X(r):.1f},{Y(z):.1f} L{tx + 6:.1f},{ty - 4:.1f}" '
                 f'stroke="{NOTE}" stroke-width="0.8" fill="none"/>')
        o.append(f'<circle cx="{X(r):.1f}" cy="{Y(z):.1f}" r="2.2" fill="{NOTE}"/>')
        text(tx, ty, label, anchor="end")

    # paper line
    o.append(f'<line x1="8" y1="{Y(z_nib):.1f}" x2="{w - 8}" y2="{Y(z_nib):.1f}" '
             f'stroke="#c0392b" stroke-width="1.4" stroke-dasharray="7 5"/>')
    text(12, Y(z_nib) + 15, "paper", 11, fill="#c0392b")

    # pen: barrel plus conical nose
    z_bar = z_nib + NOSE_LEN
    o.append(f'<rect x="{X(-p.pen_d / 2):.1f}" y="{Y(ZHI):.1f}" '
             f'width="{p.pen_d * S:.1f}" height="{(ZHI - z_bar) * S:.1f}" '
             f'fill="{PEN}" stroke="{PEN_INK}" stroke-width="1"/>')
    o.append(f'<path d="M{X(-p.pen_d / 2):.1f},{Y(z_bar):.1f} '
             f'L{X(-NIB_D / 2):.1f},{Y(z_nib):.1f} '
             f'L{X(NIB_D / 2):.1f},{Y(z_nib):.1f} '
             f'L{X(p.pen_d / 2):.1f},{Y(z_bar):.1f} Z" '
             f'fill="{PEN}" stroke="{PEN_INK}" stroke-width="1"/>')

    # the printed part, mirrored about the axis
    for sign in (1, -1):
        pts = " L".join(f"{X(sign * r):.1f},{Y(z):.1f}" for r, z in poly)
        o.append(f'<path d="M{pts} Z" fill="{BODY}" stroke="{INK}" '
                 f'stroke-width="1.3" stroke-linejoin="round"/>')

    # centre line
    o.append(f'<line x1="{cx:.1f}" y1="{Y(ZLO):.1f}" x2="{cx:.1f}" '
             f'y2="{Y(ZHI):.1f}" stroke="#aab" stroke-width="0.7" '
             f'stroke-dasharray="9 3 2 3"/>')

    bore_r = (p.pen_d + p.clearance) / 2.0 - p.rib_h
    hub_r = (p.pen_d + p.clearance) / 2.0 + p.hub_wall
    rim_in = r_out - p.rim_width

    leader(-bore_r, 26.0, cx - r_out * S - 16, Y(30.0), "ribbed bore, grips 35 mm of barrel")
    leader(-(p.pen_d - p.seat_drop) / 2, p.seat_z, cx - r_out * S - 16, Y(9.0), "seating edge – nose lands here")
    leader(-(rim_in + p.rim_width / 2), 10.0, cx - r_out * S - 16, Y(-4.0), "heavy rim = flywheel")
    leader(-(hub_r + 4.0), 9.0, cx - r_out * S - 16, Y(-11.0), "45° web, prints unsupported")

    text(cx, 20, "spinning-top-pen · 11.5 mm barrel · section", 13,
         anchor="middle", fill=INK, weight="600")
    text(w - 14, h - 30, f"nib protrudes {-z_nib:.0f} mm", 11, anchor="end")
    text(w - 14, h - 15, f"leans {lean:.0f}° before the rim touches", 11, anchor="end")

    o.append("</svg>")
    sys.stdout.write("\n".join(o) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
