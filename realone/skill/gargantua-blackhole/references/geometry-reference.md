# Geometry reference

Lens units below are before `LENS_SCALE = 0.4`; multiply by 0.4 for scene units.

## Shell mesh

| Quantity | Value | Source |
|---|---|---|
| Cube, 9 cuts | 602 verts, 600 quads | STATED, counted in Blender |
| After subsurf 1 and To Sphere | 2402 verts, 2400 quads, radius 1.2775 | counted in Blender |
| Transform scale | 0.8, so the innermost shell has radius 1.022 | STATED |

## Shell distribution

    scale(i) = (i / (count / 4.25)) ^ 2.5 + 1        i = 0 .. count - 1

With 64 shells the radii run from 1.02 to 37.6. Eighteen shells sit inside radius 2.5. All constants
STATED.

**Realize Instances is required.** Object texture coordinates of an unrealized instance are local to that
instance, so every shell would report the same distance and receive the same IOR.

## Objects

| Object | Geometry | Notes |
|---|---|---|
| `shell` | source mesh | hidden, referenced by Object Info |
| `Lens` | host cube + Geometry Nodes, 153,728 verts evaluated | scale 0.4 (ESTIMATED) |
| `Event Horizon` | UV sphere, radius 0.5 (tutorial lens) or 0.99 (other lenses) | must sit inside the innermost shell |
| `Disk Stand-in` | annulus with checker | render-hidden; rotate it to rotate the disk |
| `Accretion Disk` | flat cylinder, or `--domain cube` for the tutorial's 60x cube | Copy Rotation from the stand-in |
| `Camera` | 300 mm | see lighting-and-rendering.md |

**Cylinder instead of cube (ADDED).** The masks are zero outside the disk, so both domains give the same
disk. Cycles derives its step size from the mean side of the volume's bounding box, so the cube at step
rate 0.1 marches in 0.8-unit steps through mostly empty space. The cylinder at 0.25 marches in about
0.5-unit steps and skips the empty space.

## Disk dimensions (scene units)

| Quantity | Tutorial lens | Geodesic lens |
|---|---|---|
| Critical impact parameter (shadow radius) | 2.08 | 2.19 |
| Inner radius | 3.1 (ESTIMATED) | 2.1, the ISCO in isotropic coordinates (ADDED) |
| Outer radius | 12.5 (ESTIMATED; narration says "about 10") | 12.5 |
| Domain half height | 0.5 | 0.5 |
