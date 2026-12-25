# Shader node configurations

Labels: STATED = spoken in the video, SEEN = visible on screen, FILE = from the author node file, ESTIMATED = calibrated, ADDED = ours. See video-walkthrough.md. All trees are
built in `scripts/materials.py`.

## Lens: `lens_material("tutorial")`

    Texture Coordinate.Object -> Length = r
    r -> Power 2 -> Multiply 2.8 -> Subtract 1.4 -> Power -0.5
      -> Multiply (ramp) -> Divide 64 -> Power 1.74 -> Multiply 22 -> Add 1 -> Refraction IOR
    Layer Weight (blend 0.9).Facing -> Color Ramp (14.6 until 0.95, black at 1.0) = ramp
    r -> Map Range (2.37..4 -> 2..1) -> Refraction Color          the halo

| Value | Status |
|---|---|
| 2, 2.8, 1.4, -0.5, 64, 0.9, 2.37, 4, 2, 1 | STATED |
| 1.74 and Multiply then Add | STATED, SEEN |
| 22 | STATED ("22, maybe a little bit more"); the still shows 20.8 while it is being dragged |
| Order of the first five nodes | ESTIMATED from the narration |
| Ramp 14.6 / 0.95 | ESTIMATED by ray simulation |
| Exact radial normals fed to Layer Weight and Refraction | ADDED |

**Other shell counts.** The divisor is the shell count (STATED). Because of the 1.74 power that alone would change
the lens, so the code also scales the 22 by `(count / 64) ^ 0.74` and the halo peak to `2 ^ (64 / count)` (ADDED).
The shadow radius is then 4.9, 5.2 and 5.3 lens units for 32, 64 and 128 shells. Both factors are neutral at 64.

**Why the ramp exists.** A ray grazing a shell is refracted by a finite angle however small the IOR step
is, so each shell's rim shows as a line. The ramp fades the IOR to 1 at grazing angles.

**Why the halo gives a hairline ring.** Every crossing below radius 4 multiplies the ray by up to 2. A ray
that just escapes makes many such crossings (about 1000x in total), one 4 % further out only about 3x.
Captured rays hit the zero-emission sphere and stay black. Keep `sample_clamp_indirect` at 10 or the ring
becomes fireflies.

## Lens: `lens_material("geodesic")` (ADDED)

    IOR = 1 + 0.293 * cos(theta)^1.7614 * (r + 0.8781)^-0.9423        no halo colour

Least-squares fit to the exact Schwarzschild deflection integral. The constants are tied to 64 shells and
the shell distribution in geometry-reference.md. Deflection in degrees, each lens measured against its own
shadow radius by tracing rays through the shells:

| Impact parameter / shadow radius | 1.05 | 1.2 | 1.5 | 2 | 3.1 |
|---|---|---|---|---|---|
| Exact Schwarzschild | 154 | 87 | 52 | 32 | 18 |
| Geodesic lens | 106 | 72 | 48 | 32 | 17 |
| Tutorial lens | 62 | 34 | 19 | 11 | 5 |

RMS error from 1.06 to 5 shadow radii: 8.2 deg (tutorial lens 28.2). From 1.5 to 5: 2.3 deg (tutorial 16.9).
The error is largest right at the shadow edge, where 64 shells
cannot follow a ray that nearly orbits the hole, so higher-order photon rings are not resolved.

`"schwarzschild"` instead uses the metric's refractive index per shell without an edge fix. It is kept for
study only: with 64 shells it shows strong combing.

## Accretion disk: `disk_material()`

    emission   = donut * height * (large * medium * fine) ^ contrast * strength -> Emission
    absorption = same structure, other seeds, taller, wider                     -> Volume Absorption
    Add Shader -> Material Output.Volume

| Block | Values | Status |
|---|---|---|
| Donut: length, Map Range, Float Curve | inner 3.1, outer 12.5, curve in `DISK` | structure STATED, numbers ESTIMATED |
| Height: Z * thickness, Absolute, Map Range, Float Curve | range -1..1 here; -0.1..0.1 in the tutorial, which only shifts the scale of the multiplier | structure STATED |
| Thickness from multifractal noise, From 0.2..4 | To 5..100 in the tutorial; 3.4..28 here | STATED / ESTIMATED |
| Noise detail 15, dimension 0.12 | 4 to 7 here; finer octaves are below one pixel at 1080p | P, reduced for speed |
| Multiply three noises, small add, power for contrast | floor 0.05, power 2 | structure STATED |
| Emission strength | 25 in the tutorial, 85 here because the contrast power darkens the mean | STATED / ESTIMATED |
| Absorption density | 13 | ESTIMATED |
| Emission colour "golden red", absorption "dark brown" | (1, .54, .29), (.16, .07, .035) | hue STATED, numbers ESTIMATED |
| Z squash 6 | | STATED |

## "spiraling" group

    Spherical(P) -> Phi + twist * sqrt(R) / 4 + random -> wrap -> |Phi| -> * streak -> Cartesian -> * (1, 1, zsquash)

- `Spherical`: R = length, Theta = atan2(length(x, y), z), Phi = atan2(y, x). `Cartesian` is its inverse. FILE
- `streak` (0.27) squeezes Phi so noise stretches into long arcs. ESTIMATED
- `twist` (3) shears the pattern into a spiral; the narration maps it to 0..5 and then lowers it. STATED
- `|Phi|` is ADDED. `atan2` jumps at +-180 degrees and squeezed noise shows that as a hard radial cut.
  Folding makes both sides equal. Set `seam_fix` to 0 for the original behaviour.

## Musgrave to Noise Texture (Blender 4.1+)

    noise_type = "MULTIFRACTAL", normalize = False
    detail     = musgrave_detail - 1
    roughness  = lacunarity ** -dimension        dimension 0.12 -> roughness 0.92
