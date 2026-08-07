# Spinning top pen holder

A 3D-printable spinning top that clamps an ordinary pen or marker down its
centre. The pen's nib pokes out the bottom and becomes the pivot, so when you
spin the top on a sheet of paper it draws its own wandering pattern as it
precesses.

Same idea as the Kmart "spinning top markers" toy, except it takes pens you
already own — and it is sized for spin time rather than for a toy aisle.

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

All are 100 mm across and about 101 g of PLA. The listed pens are indicative —
models vary, so trust your calipers over the table. Anything in between:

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
| Walls | 4 |
| Infill | 100 % |
| Brim | recommended — the base is two separate contact rings |
| Material | PLA is fine; PETG is slightly denser and less brittle |

This is a ~7 hour print. Don't lightweight it: mass is what keeps the pen's
own weight from destabilising the top (see below). Note the rim is 5.5 mm
wide and the web 2.0 mm, so at 4 perimeters most of the part is solid wall
regardless of the infill number — the setting matters less than it looks.

## Sizing it for spin time

`spin_model.py` computes the mass properties exactly from the model geometry
and spins it down under tip friction and air drag, stopping when the top can
no longer hold itself upright. Run it yourself:

```sh
python3 spin_model.py --nib 0.7 --mu 0.30    # e.g. a gel pen
```

Two results set the design:

**Mass nearly cancels in tip friction.** Inertia is `M·k²` and the friction
torque at the nib is `μ·M·g·a`, so `M` divides out and only the radius of
gyration `k` survives. Radius is the lever; weight is not.

**Air drag scales as R⁵** while stored momentum only scales as `k²`, so there
should be a ceiling on diameter. There isn't one in the printable range — at
100 mm air drag is still only ~21 % of the braking torque. What actually binds
is **lean clearance**: the nib protrudes 14 mm, so a wider disc reaches the
paper at a shallower tilt.

| Disc | Spins upright | Still turning | Lean | Mass |
| --- | --- | --- | --- | --- |
| 56 mm | never | 15 s | 32° | 31 g |
| 70 mm | 13 s | 28 s | 25° | 51 g |
| 84 mm | 29 s | 45 s | 20° | 71 g |
| **100 mm** | **50 s** | **68 s** | **17°** | **105 g** |
| 120 mm | 80 s | 101 s | 14° | 157 g |

100 mm is the shipped default: it fits every bed, keeps a usable 17° of tilt,
and is where mass and print time stop buying much. Go wider with `--disc-od`
if you accept the clearance.

The first row is the interesting one. The original 56 mm version **never spins
true** with a full-length pen in it — a 140 mm pen standing on a small top is
enough to put it below the stability threshold from the moment you launch it.
That is what drove the size up.

### The pen matters more than the top

Nothing in the geometry comes close to the effect of which pen you use, at a
fixed 92 mm disc:

| Nib | Spins upright | Still turning |
| --- | --- | --- |
| ballpoint, 0.4 mm | 99 s | 157 s |
| gel, 0.7 mm | 56 s | 84 s |
| fineliner, 1.0 mm | 36 s | 53 s |
| felt / chisel, 1.8 mm | 17 s | 24 s |

A small hard ball on a low-friction ink beats a soft wide felt tip by about
6×. If spin time is what you're after, use a ballpoint. A **shorter** pen also
helps — trimming 140 mm down to 80 mm adds about 15 % — because it is the pen
standing above the top that destabilises it.

`μ` and the nib contact radius are estimates, so read the absolute seconds as
indicative. The ratios come from the exponents in the model and are solid.

## Using it

Push the pen in from the top until it stops. It seats itself: the nose cone
lands on the internal ledge, which centres it and sets the depth. Don't force
it past that point.

Spin it by rolling the pen barrel between your palms, then set it down on
paper. Take the cap off first. To swap pens, pull straight up — the fit is a
light press so it doesn't drop out mid-spin.

## How the pen is held

Two features do the work:

- A **long ribbed bore** running the height of the hub. Six ribs bring the
  effective diameter to 0.25 mm under the barrel, so the pen is a light press
  fit, held coaxial over about 28 mm.
- A **seating edge** 2 mm up from the base, where the bore steps down to a
  hole 1.5 mm smaller than the barrel. The pen's conical nose lands on that
  circular edge, which centres it precisely and sets the nib protrusion.

It's worth saying why it isn't done the obvious way, with two tapered collars
gripping the barrel top and bottom. It can't work: a rigid bore only ever
touches a straight barrel on **one** ring, because anything the barrel passes
through it doesn't contact. Two identical tapers just means the upper one
catches first and the nib never reaches the paper. Bearing on the nose cone
instead is what makes the second constraint real.

The rest follows from printability: mass sits in a 5.5 mm rim at the outside
for maximum `k`, carried by a 45° web so the part prints without supports, and
the rim's bottom edge is chamfered up 1.5 mm to buy a little extra lean.

## Tuning

| Symptom | Fix |
| --- | --- |
| Pen is loose / falls out | `--clearance 0.2` or `--rib-h 0.4` |
| Pen won't push in | `--clearance 0.5` or `--rib-h 0.2` |
| Nib doesn't reach the paper | `--seat-z 1.0`, or `--seat-drop 1.0` |
| Nib sticks out too far | `--seat-drop 2.5`, or `--seat-z 4` |
| Scrapes the paper when it leans | `--disc-od 84` |
| Want even longer spin | `--disc-od 120`, and use a ballpoint |
| Too big for the bed | `--disc-od 70` |

How far the nib protrudes depends on the shape of your pen's nose, which the
model can't know. A long tapered nose (Sharpie) gives around 14 mm; a blunt
one gives less. More protrusion means more lean before the rim scrapes, so err
on the generous side — a pen that seats too deep can be shimmed with tape on
the barrel, but one that doesn't reach can't.

`python3 generate_top.py --help` lists every parameter.

## Files

```
generate_top.py       parametric model + STL writer (stdlib only)
spin_model.py         mass properties and spin-down model used to size it
make_section_svg.py   redraws docs/section.svg
stl/                  the five preset bore sizes, all 100 mm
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
