# Spinning top pen holder

A 3D-printable spinning top that clamps an ordinary pen or marker down its
centre. The pen's nib pokes out the bottom and becomes the pivot, so when you
spin the top on a sheet of paper it draws its own wandering spirograph
pattern as it precesses.

Same idea as the Kmart "spinning top markers" toy, except it takes pens you
already own instead of shipping its own.

![section](docs/section.svg)

## Pick a file

Measure your pen's **barrel** — the straight part, not the grip bulge and not
the nose cone — and print the closest size. Everything is in `stl/`.

| File | Barrel | Typically fits |
| --- | --- | --- |
| `spinning-top-pen-8.0mm.stl` | 8.0 mm | BIC Cristal and similar slim ballpoints |
| `spinning-top-pen-9.5mm.stl` | 9.5 mm | slim gel pens |
| `spinning-top-pen-11.5mm.stl` | 11.5 mm | Sharpie Fine, most gel/rollerballs with a grip |
| `spinning-top-pen-13.0mm.stl` | 13.0 mm | chunky barrels, paint markers |
| `spinning-top-pen-16.5mm.stl` | 16.5 mm | whiteboard and chisel-tip markers |

The listed pens are indicative — models vary, so trust your calipers over the
table. Anything in between, generate it:

```sh
python3 generate_top.py --pen-d 12.2 -o stl/my-pen.stl
```

Python 3.8+, standard library only. No OpenSCAD, no numpy, no CAD package.

## Print settings

| | |
| --- | --- |
| Orientation | as modelled — flat side down, hub pointing up |
| Supports | **none needed**, nothing overhangs past 45° |
| Layer height | 0.2 mm |
| Walls | 3 |
| Infill | 40 % minimum; **80–100 % spins noticeably longer** |
| Brim | recommended — the base is two separate contact rings |
| Material | PLA is fine; PETG is slightly denser and less brittle |

About 23 cm³, so roughly 29 g of PLA at 100 % infill. Mass in the rim is the
whole point of the design, so this is not a good part to lightweight — the
rim is what stores the spin energy.

## Using it

Push the pen in from the top until it stops. It seats itself: the nose cone
lands on the internal ledge, which centres it and sets the depth. Don't force
it past that point.

Spin it by rolling the pen barrel between your palms, or by flicking the
fluted rim, then set it down on paper. Take the cap off first.

To swap pens, pull straight up. The fit is deliberately a light press so the
pen doesn't drop out mid-spin.

## How the pen is held

Two features do the work:

- A **long ribbed bore** running the full height of the hub. Six ribs bring
  the effective diameter to 0.25 mm under the barrel, so the pen is a light
  press fit, held coaxial over about 35 mm of its length.
- A **seating edge** 2 mm up from the base, where the bore steps down to a
  hole 1.5 mm smaller than the barrel. The pen's conical nose lands on that
  circular edge, which centres it precisely and sets how far the nib sticks
  out.

It's worth saying why it isn't done the obvious way, with two tapered collars
gripping the barrel top and bottom. It can't work: a rigid bore only ever
touches a straight barrel on **one** ring, because anything the barrel passes
through it doesn't contact. Two identical tapers just means the upper one
catches first and the nib never reaches the paper. Bearing on the nose cone
instead is what makes the second constraint real.

The rest of the shape follows from printability and spin time — the mass sits
in a 4 mm rim at the outside for maximum rotational inertia, carried by a
45° web so the whole thing prints without supports, and the rim's bottom edge
is chamfered up 1.5 mm to buy a little extra lean before it scrapes.

## Tuning

Reprint with an override if something isn't right:

| Symptom | Fix |
| --- | --- |
| Pen is loose / falls out | `--clearance 0.2` or `--rib-h 0.4` |
| Pen won't push in | `--clearance 0.5` or `--rib-h 0.2` |
| Nib doesn't reach the paper | `--seat-z 1.0`, or `--seat-drop 1.0` |
| Nib sticks out too far, top is tippy | `--seat-drop 2.5`, or `--seat-z 4` |
| Want longer spin | `--disc-od 64 --rim-width 5` |
| Won't fit the bed / want it smaller | `--disc-od 46` |

How far the nib protrudes depends on the shape of your pen's nose, which the
model can't know. A long tapered nose (Sharpie) gives around 14 mm; a blunt
one gives less. More protrusion means more lean before the rim scrapes, so
err on the generous side — a pen that seats too deep can always be shimmed
with a wrap of tape on the barrel, but one that doesn't reach can't.

`python3 generate_top.py --help` lists every parameter.

## Files

```
generate_top.py       parametric model + STL writer (stdlib only)
make_section_svg.py   redraws docs/section.svg
stl/                  the five preset sizes
docs/section.svg      the drawing above
```

`generate_top.py` is the source of truth — the STLs are generated output.
Regenerate all of them with `python3 generate_top.py --all`.

The model is built as a surface of revolution of one closed meridian polygon,
with per-vertex n-fold radial modulation for the bore ribs and rim flutes.
Because the bore runs right through, the mesh is a closed torus-topology
surface needing no end caps, and the script asserts watertightness — every
directed edge used exactly once, every edge paired with its reverse — before
writing each file.
