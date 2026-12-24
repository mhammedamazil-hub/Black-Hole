# Tutorial reconstruction from actual video frames (XWv1Ajc3tfU, watched in full)

Frames were obtained with `.github/workflows/fetch-tutorial-frames.yml`
(run 51638945776): the full 36:37 video (Archive.org mirror
`youtube-XWv1Ajc3tfU`) was downloaded on the GitHub runner and 220 frames
extracted every 10 s at 854 px into `tutorial-frames/` on this branch.
This document records what the frames + narration actually show, step by
step, and which constants are (a) narrated exact, (b) read off node panels
in full-resolution frames, or (c) still unrecorded and therefore
calibrated by comparison renders against his own output frames.

Reference outputs (his, in the video):
- Intro hero renders f0001/f0002/f0006 (0:00–1:00) — polished Gumroad-file
  shots, *more* refined than the tutorial build itself.
- **Raw tutorial render f0195 (32:20)** — "Frame:1 | Time:07:08.10 |
  Mem:568.05M". Pure-black background, silhouette diameter ≈73% of frame
  height, centre ≈(0.70W, 0.50H), thick streaky halo band above the
  silhouette, thinner arc below, front disk band crossing at ≈+13°,
  bright hairline photon ring just inside the silhouette edge.
- **Composited final f0215 (35:40)** — same render + compositor: navy
  ambient glow (blue-blurred copy added over everything, silhouette
  interior turns navy), warm bloom.

## Step-by-step (frame times are video timestamps)

### Render setup (1:20–2:00, f0009–f0012)
- Cycles, GPU Compute, **128 samples** (adaptive threshold **0.0100**,
  denoising on — read off panel f0177/f0185), **Filmic + Medium High
  Contrast**. Default light deleted. World set absolute black later.

### Lens shell source (2:00–3:50, f0013–f0024)
- Cube → Edit Mode → Subdivide **9 cuts** → Shift+Alt+S To Sphere →
  Shade Smooth → Subdivision Surface ×1 → Apply → To Sphere again →
  rename **Shell**. (Circle-curve light-bending analogy 2:10–2:40 is
  didactic only; deleted/ignored.)
- Our build: UV sphere + subdivision (documented adaptation; the
  cube-to-sphere vertex distribution is irrelevant to refraction).

### Lens Geometry Nodes (3:50–6:00, f0025–f0036)
- New Cube object → GN modifier **Lens** (material assigned via
  Set Material from Group Input).
- Object Info (Shell) → Transform Geometry, **Scale 0.8** →
  Geometry to Instance → Duplicate Elements (Instance, Amount ←
  Integer **64**) → Scale Instances ← math chain:
  **Index → Divide 4.25 → Power 2.5 → Add 1** (f0032 shows the Divide
  node; narration verbatim). Scale_i = (i/4.25)^2.5 + 1, i = 0..63, so
  object-space radii span 0.8 … ≈678 (dense near centre — the intent).
  **V1/V2 normalised this chain; V3 implements it literally** — this is
  the single biggest structural difference from V2.
- Realize Instances → Set Shade Smooth (checked) → Set Material.
  Evaluated mesh ≈153,738 verts (spreadsheet, f0061).

### Stand-in disk + coordinate groups (6:00–9:30, f0042–f0057)
- Circle mesh scaled up (≈radius 8 world), Emission + Checker
  (darkened), Texture Coordinate Object with much-lowered scale via
  Spherical→Combine(XYZ-swapped)→Cartesian round-trip (f0053–f0057:
  radial wedge checker confirms his group maths: Radius = length,
  Theta = angle above/below horizon, Phi = rotation about Z).
- Appended "Spherical Coordinates" / "Cartesian Coordinates" groups
  (linked in description; rebuilt from maths here, as in V1).

### Lens shader (9:30–13:00, f0058–f0084) — narration + panel reads
- Delete Principled → **Refraction BSDF** (Roughness 0).
- Bounces (f0076/f0090 panels): **Total 128, Transmission 128**,
  Diffuse 4, Glossy 4, Volume 0, Transparent 8. ("exactly double" the
  64 shells.)
- IOR chain (narration; Divide 64.000 read in f0071):
  Object Length → **Add 1** → **Subtract 1.4** → **Power −0.5** →
  **Divide 64** → × facing ramp → two parallel power terms
  **×2.8·(·)^2** and **×22·(·)^1.74**, summed, +1 → IOR.
  The narration's tail topology is garbled; V3 implements this
  parallel-sum reading with a tunable gain and calibrates it.
- Layer Weight **Facing, Blend 0.9** → ColorRamp (f0076: a white stop
  at **Pos 0.910**) → Multiply into the IOR excess, suppressing bending
  at grazing shell edges (the dark ring artefacts visible f0069/70).
  Ramp rebuilt as stops (0→0.0) → (0.91→1.0).
- Event horizon (f0074): UV sphere, Shade Smooth, scaled to **≈0.1**,
  Emission Strength **0** (black occluder). V3: radius 0.1, visible.
- Halo ring (12:10–12:40, f0073–f0077): Texture Coordinate → Vector
  Math Length → **Map Range** (narration: From Min **2.37**, From Max
  **4**; To Min **2**, To Max **1**) → plugged into the Refraction
  **Color** slot, artificially amplifying transmitted light near the
  ring. (f0090 shows this Map Range mid-edit with From 0..1; the
  narrated 2.37..4 / 2..1 values are used, gain tunable.)
- Lens object then **scaled down** ("a bit… more workable", numeric
  value never stated — calibrated in V3, starting ≈0.01).

### Camera (13:00–16:40, f0085–f0101)
- **Focal length 300 mm**, clip start/end adjusted (panel reads
  **Clip 0.01 – 1000 m**, f0115). Render Region used while tuning.
  Framing by eye (calibrated in V3 against f0195).

### Accretion disk volume (16:50–31:50, f0102–f0194)
- Cube, Edit Mode scale **×60 on X/Y only** (120×120×2 m, f0177 panel),
  rename **Accretion disc**, **Copy Rotation constraint → stand-in
  disk**, stand-in hidden, World absolute black.
- Shader: Principled deleted; **Emission → Volume** and
  **Volume Absorption → Density**, joined by **Add Shader** (both
  volume outputs; surface empty).
- Donut mask: TexCoord(Object) → Length → Map Range (inner ≈2.3,
  outer ≈10.5 object units; inner value dragged by eye, unrecorded) →
  **Float Curve** read in f0115: points at **x=0.189** (peak ≈1.0) and
  **x=0.400** (≈0.35), tail →0 at 1.0 → into Emission Strength chain.
- Height mask: Separate XYZ → Z ×(1, later noise-driven) → duplicate →
  Absolute → Map Range → Float Curve (bell). Map Range read in f0126:
  **From −0.100 … 0.100, To 0…1** (pre-grouping snapshot); Float Curve
  bell points (0.5→1.0, 1.0→0). Grouped afterwards into a **"Thickness"**
  Value node (±value into From Min/Max) so both layers share one knob.
  Final Thickness value unrecorded ("much larger" than 0.1, then
  Z-multiply increased) — calibrated in V3.
- Thickness wobble: **Musgrave Texture (Multifractal**, f0138) →
  Map Range (From 0.2…4 narrated) → into the Z-multiply value.
- Noise coordinates: TexCoord(Object) → Spherical → Vector Math
  Multiply **(1,1,2)** → math between Spherical and Cartesian:
  **Theta → Power, exponent −1.2** (grouped as **"Twist"** Value);
  **Phi += SpiralAmount × MapRange(sqrt(Radius))** — the sqrt group
  (f0151: Power exponent 0.500 on Length; f0153 Map Range **From Max
  5.440**, To 0…1), plus a rotation-offset Value (group input,
  randomised per noise copy). Cartesian → noise vectors. The group is
  renamed **"Spiraling"** (chunk 3 narration).
- Noise detail: two Noise/Musgrave textures multiplied (large-scale
  bottom, very-high-scale top), each **Dimension lowered** (values
  unrecorded), optional Power = contrast, small **+Add floors** so the
  mask never reaches zero, then **×25** ("laughably huge… more like
  25") into Emission Strength chain (mask × noise-chain × 25).
- Absorption copy: whole emission mask chain duplicated
  (Ctrl+Shift+D keeping links), fed to **Volume Absorption Density**;
  colour set **dark brown** (f0177 picker shows grey V=0.8 mid-drag);
  wider radial falloff, **thinner** Thickness than emission, noise
  compressed more ("set this to a six" — rebuilt as Z-multiply 6 on
  the absorption noise coords), rotation offsets randomised.
  Absorption density multiplier unrecorded — calibrated in V3.
- Emission colour: single colour on the Emission node, dragged
  red→gold (f0185 picker mid-drag: H 0.000 S 0.571 V 1.000 pink-red;
  final ≈ gold, calibrated against f0195).
- Volume render settings: **Step Rate 0.10** (Viewport 0.10),
  **Max Steps 64** (panels f0177+).

### HD render + compositor (31:50–35:50, f0195–f0216)
- Raw render f0195 (above). Compositor (f0201 Glare popup read):
  **Glare: Streaks, High, Iterations 3, Color Modulation 0.000,
  Mix −0.770, Threshold 1.000, Streaks 4, Angle Offset 0°, Fade 0.900**.
- **Blur (Gaussian) ≈50 px → Mix(Add) factor ≈0.1** (bloom).
- Duplicate: **Blur ≈750 px** (sizes read f0211) → **Hue Saturation
  Value** (hue shifted orange→blue; exact fields blurry in f0211,
  calibrated against f0215) → Mix(Add) ≈0.1. This produces the navy
  ambient glow over the black world (silhouette interior goes navy).
- Denosing: render-time denoiser (not a compositor node); threshold
  0.1 works for animation, 64 samples can suffice (narration).

## What V3 changes vs V2 (Gumroad-calibrated)
1. Literal GN scale chain (i/4.25)^2.5+1 (was normalised — outer
   radius 4.2 object units; now ≈678, denser centre).
2. Lens IOR: transcript-literal chain on Object-space Length via
   Geometry Position × (1/lens_scale); halo MapRange 2.37..4 → 2..1
   into Refraction **Color** (was 1→1.35 tint).
3. Event horizon radius **0.1, visible** (was 0.05 hidden).
4. Disk: single gold Emission colour (was radial ramp); donut curve
   = his f0115 shape; thickness bell (0.5→1); Musgrave Z-wobble;
   spiral MapRange FromMax **5.44**; noise cartesian mode (was polar
   experiment); faithful 120×120×2 box.
5. World **black** (was navy gradient — navy now comes only from the
   compositor blue blur, exactly as in the video).
6. Bounces Total/Transmission **128** (=2×64, was 8×shells), Diffuse 4,
   Glossy 4, Volume 0, Transparent 8; threshold **0.01** at 128 spp.
7. Compositor: Glare Mix **−0.77**, mixes **0.10/0.10**.
8. Camera calibrated to **f0195** (the tutorial's own render), not to
   the Gumroad hero (which remains a secondary reference).

---

## Appendix: V3 calibration results (measured against f0195/f0215)

Constants the video does not record were calibrated empirically (headless
Blender 4.2, CPU). Key findings, in order of importance:

1. **Halo colour compounding (critical).** The tutorial's halo Map Range
   (2.37..4 -> 2..1) feeds the Refraction *Color* socket. Cycles multiplies
   throughput by that colour at *every* shell crossing, so inner-annulus
   rays crossing ~8 inner shells twice are amplified by up to 2^16. Disk
   emission/absorption knobs then appear to have almost no effect on the
   halo core (verified by EXR radiance measurements: pixels stayed at
   radiance ~170 when emission was cut 64x). Calibrated fix:
   `lens_halo_to_min = 1.08` (~x3.4 total at the photon ring), which
   restores mid-tone textured halo matching f0195.
2. **Geometry Position length scale.** On Blender 4.2, Geometry Position
   on GN-realized geometry returns evaluated object-space coordinates, so
   the faithful `lens_length_scale` is 1.0 (not 1/lens_scale). With
   length_scale=100 the IOR gradient vanishes (no bending at all).
3. **Capture calibration.** Edge-on stand-in tests overestimate bending
   vs the hero view. Final: `lens_ior_gain = 3.8`, `lens_scale = 0.0164`
   gives capture radius ~= disk inner radius 2.3 (no dark gap ring, halo
   abuts the hairline). Gains below ~2.6 collapse capture abruptly
   (sub-critical lens); the tutorial-literal gain 1.0 with this tail
   reading barely bends, so `ior_gain` is a genuine calibration knob for
   the garbled tail narration.
4. **Facing ramp direction verified.** Inverting the ramp colours
   (white at 0) kills bending almost entirely; the shipped wiring
   (black at 0 -> white at 0.910, Blend 0.9) is correct.
5. **Camera.** distance 98, elevation 6.5 deg, roll -18 deg,
   shift_x -0.25, shift_y 0.03 (300 mm) -> silhouette ~73% frame height
   centred ~(0.70W, 0.50H), front band ascending ~13 deg crossing below
   centre, matching f0195.
6. **Disk.** emission 3.2 / absorption 38, emission contrast 1.9 floor
   0.04, absorption contrast 1.6, scales em 3/40 dims 0.15/0.4, abs 2/20,
   spiral 7.0, gold (1, 0.68, 0.36). (Equivalent to the tutorial's x25
   chain under a different mask normalisation.) Radial curve tail
   shallowed vs the f0115 guess to match the front-band fade.
7. **Compositor mixes reduced** (small 0.06 / large 0.035): at the
   tutorial's remembered ~0.10 the blurred HDR halo floods the
   silhouette interior blue; f0215's glow is subtle.

### Known remaining defect

Concentric shell terraces in the halo (brightness steps at shell radii
in impact-parameter space, ~12 rings across the halo band). Ruled out:
volume step rate / max steps, denoiser, refraction roughness (0.03-0.12),
shell faceting (icosphere vs UV sphere identical), facing-ramp
inversion, tail topology (parallel vs plus-one). They are intrinsic to
the discrete 64-shell landing map at the calibrated (supercritical)
profile and were also present in V2 (fold grooves). The tutorial render
does not show them; closing this gap likely requires the author's exact
garbled-tail constants, which the narration does not record.
