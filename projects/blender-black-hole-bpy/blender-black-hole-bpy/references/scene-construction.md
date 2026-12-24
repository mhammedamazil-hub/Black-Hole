
> **V2 update:** the framing numbers below describe the V1 build. The current defaults (distance 85, elevation 6°, roll −6°, shift_x −0.20) were measured from the reference renders — see `visual-difference-analysis.md` §Resolution. The tutorial-narrated values (300 mm, shell curve, bounces intent) are unchanged.
# Scene construction

All units are Blender units. Object coordinates in shaders are the
*mesh-local* coordinates of the object being shaded (scales applied
to meshes where the tutorial edits in Edit Mode).

## Objects

| Object | Type | Purpose | Tutorial origin |
|---|---|---|---|
| `Shell` | UV sphere r=1, smooth, Subdiv ×1 applied | GN instance source; `hide_render=True` | Cube→9 cuts→ToSphere→Subdiv→ToSphere (equivalent sphere) |
| `Lens` | Cube + Geometry Nodes modifier "LensGeometryNodes" | The 64 nested refractive shells | exact concept/constants |
| `EventHorizon` | UV sphere r=1.25, smooth | Pure-black occluder (Emission 0) | tutorial sphere "shrunk to ~0.1" (see note) |
| `StandinDisk` | Circle r=6, NGON fill | Checker test disk to preview lensing; hidden | exact |
| `AccretionDisk` | Box 36×36×2 (half-extent 18) | Volume host for the disk shader | tutorial: cube scaled ×60 on X/Y (half 60); ours 18 because every mask is 0 beyond r=13 — Percy: a 120-wide box only makes Cycles march empty volume |
| `Camera` | 300 mm, clip 1–1200 | Telescopic hero camera | exact focal |

The disk carries a **Copy Rotation** constraint targeting the
stand-in disk, exactly as the tutorial (so rotating the stand-in
re-aims the disk plane).

## Lens distribution maths

Geometry Nodes (`geometry.create_lens_object`):

```
Shell ─ ObjectInfo ─ Transform(scale 0.8) ─ GeometryToInstance
  ─ DuplicateElements(INSTANCE, Amount = shell_count)
  ─ ScaleInstances(scale = 0.8 · (1 + 4.25 · (Index/(count−1))^2.5))
  ─ RealizeInstances ─ SetShadeSmooth ─ SetMaterial(LensMaterial) ─ Out
```

The narrated constants 0.8 / 4.25 / 2.5 / +1 are used verbatim. The
normalisation `(Index/(count−1))` is our reconstruction: without it
the narrated divide-by-4.25 sends the outermost shell to radius
≈670, which contradicts the tutorial's own halo Map Range (2.37–4)
and on-screen result. With it, outer radius local = 0.8·(1+4.25) =
**4.2**, matching the halo interval the creator reads out loud.
Shells crowd inward because of the 2.5 exponent — gravity is
stronger near the centre, so more shells belong there.

The Lens *object* is scaled **0.68** before framing (tutorial:
"scale this down a bit"). World outer radius ≈ 2.86, world halo
interval ≈ 1.61–2.72 — shader Object coordinates still see the
local 2.37–4 interval, so tutorial halo constants stay exact.

Event horizon: the narration's "shrink to 0.1" cannot be a world
radius (the silhouette in the creator's renders is ~half the lens
diameter). We use r=1.25 world (ratio 0.44 of lens outer), which
reproduces that framing; flagged estimated.

## Disk box and coordinates

Mesh scale is *applied* (`transform_apply`), so Object coordinates
span ±18 (X/Y) and ±1 (Z) — radial/height masks work in world
units like the tutorial's edit-mode-scaled cube (their ±60 box
simply contains the same ±10 mask region).

## Camera framing

300 mm on a 36 mm sensor gives ≈6.9° horizontal FOV. At distance
185 the frame is ≈22×12.5 units at the origin: lens (Ø5.7 world)
fills ≈45 % of frame height, disk glow (Ø≈19–26) bleeds off the
left/right edges — the *Interstellar* hero framing. Elevation
8° (estimated from the creator's shots): much higher turns the
disk into a top-down oval hiding the silhouette; much lower
compresses the lensed back-disk into a hairline.

## Animation (optional, not in the tutorial's main flow)

`--animate-spiral` keyframes the two *Spiraling* group instances'
`Rotation Offset` 0 → π over frames 1–100 (linear), so the noise
field slowly rotates around the hole. The community also uses a
`#frame/100` driver on the same socket — keyframes are more robust
across Blender versions and survive .blend round-trips.
