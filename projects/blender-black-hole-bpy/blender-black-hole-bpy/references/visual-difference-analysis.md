# Visual difference analysis (v2 correction)

Written *before* any v2 scene changes, from actual viewed frames.

## Reference material and provenance (honest)

| Source | What | Status |
|---|---|---|
| YouTube video file `XWv1Ajc3tfU` | Original tutorial | **Not obtained.** yt-dlp re-tried with `player_client=android/web/ios/tv`: all fail `TLS/SSL connection has been closed (EOF)` — the sandbox egress allowlist (github/pypi/npm only) blocks youtube.com at network level, independent of client. `curl i.ytimg.com` likewise unreachable from bash. |
| Tutorial page via fetch tool | Metadata, description, full captions, thumbnail URL (`maxresdefault.jpg`) | Text retrieved; the thumbnail *image bytes* are not downloadable from bash in this sandbox |
| Blender Artists thread “Black Hole animation” (Jun 2023), frames BlackHoleHD03/04/11/14/18/22 | Renders by Nick Nathanson: *“Credits to AlaskanFX and Samuel Krug for their black hole tutorials”* | **Viewed directly** (downloaded via image search). Secondary reference: a remake made by following this tutorial method — not Alaskan FX's own frames |
| ArtStation “Gargantua (Shaders & Geo Nodes)” | Same-method Gargantua shot | Viewed; used only for streak/halo characteristics, not as a tutorial frame |

**Still missing:** Alaskan FX's own tutorial frames / video file.
A frame-exact acceptance test needs the user to upload the video
(or a few exported PNGs from the tutorial's final shots). Until
then, similarity is judged against the tutorial-method reference
frames above, and no claim of exact recreation is made.

Branch note: v1.0.0 is preserved (tag `v1.0.0` → commit `fea5d84`,
never moved). This session's platform fixes the working branch, so
v2 work continues on the same branch on top of v1 history; the v1
code/render remain reachable via the tag.

## What the reference actually looks like

Observed in the viewed frames (hero shots):

- **Silhouette**: perfect black circle, Ø ≈ 45–55 % of frame
  height. Interior is *pure black* (stars visible in one frame are
  lensed background, not fog).
- **Photon ring**: hairline-thin bright circle sitting *on* the
  silhouette edge — a 1–2 px line, not a halo band.
- **Lensed disk**: the back half of the disk appears as **thick,
  bright arc bands above and below the silhouette**, connecting
  tangentially into the horizontal disk. The halo is textured
  (streaks), vertically thick (≈15–25 % of silhouette Ø), and is
  the dominant visual element — the “Interstellar” look.
- **Disk**: a *thin* bright band across the middle (the disk seen
  edge-on), extending **beyond both frame edges** (cropped). The
  surface streaks run **along the orbit** — long arc streaks,
  wispy turbulent clouds, dark absorption lanes, hottest
  (white) at the inner rim touching the silhouette.
- **Front disk**: crosses the silhouette only in its **lower
  third**, as a thin bright streak.
- **Orientation**: hero compositions are tilted — disk plane sits
  at a diagonal (≈10–20° roll) and/or camera elevation ≈10–18°
  above the plane, so disk surface streaks are visible at the
  sides. Not a flat horizontal edge-on shot.
- **Colour/brightness**: white-hot inner rim → warm gold/tan →
  faint brown-red outer wisps. Background pure black with faint
  stars. No blue/teal fog wash (the tutorial's blue bloom is a
  subtle top-up at low mix, not a frame-filling wash).
- **Contrast**: high. Most of the frame is near-black; disk band
  carries extreme dynamic range (clipped white core, dim wisps).

## v1 render vs reference — major differences and causes

| # | v1 (E0) | Reference | Likely technical cause |
|---|---|---|---|
| 1 | Thin golden *circle line* around silhouette; no textured halo bands above/below | Thick streaky arc bands above/below | Lensing too weak (IOR excess ~0.4 max, facing ramp cuts silhouette rays) **and** slab too thin (emission z ±0.30 vs horizon r 1.25) so lensed back-disk image compresses to a hairline |
| 2 | Straight horizontal pancake band, ends visible inside frame | Thin band cropped by frame edges, diagonal composition | Camera distance 185 @300mm frames whole disk (Ø19 in a 22-wide frame); elevation 8° + no roll = flat edge-on symmetric shot |
| 3 | Smooth oval gradient, no streaks | Long arc streaks, wispy turbulence, dark lanes | Isotropic Cartesian noise integrated along long grazing ray paths + denoiser at 12 spp; no azimuthal stretching in the noise warp |
| 4 | Thick white/gold ring (halo tint) outside silhouette | Hairline photon ring on silhouette edge | Halo MapRange tint 1→1.35 over shells 2.37–4 local creates a broad bright shell band |
| 5 | Interior tinted teal; background blue fog | Pure black interior/background | Large-blur (750px) blue bloom at mix 0.045 still floods dark areas; blur spreads disk brightness into silhouette |
| 6 | Front disk = thick white bar across silhouette centre | Thin streak across lower third | Front slab projected height: elevation 8° puts near-side disk surface across centre; slab too thick + too bright at inner radii in front |
| 7 | Silhouette Ø ≈35 % of height, ring Ø ≈45 % | Silhouette Ø ≈50 % | Framing too wide (see #2) |
| 8 | Disk inner glow starts well outside silhouette with dark gap | Bright rim touches silhouette | Emission inner radius 1.9 vs silhouette ~1.6 world — rim should start at ≈1.35–1.5× horizon and be hottest there |

## v2 experiment plan (controlled, one factor at a time)

Baseline E0 = v1 settings, no compositor, 640×360, 16 shells,
12 spp, elevation 8°, distance 185 (`E0-v1-baseline-nocomp.png`).

- **E1 composition**: distance 185→125, elevation 8°→13°, roll −14°
  (disk cropped by frame, diagonal hero). Only camera changes.
- **E2 slab thickness**: emission thickness 0.30→0.85, absorption
  0.18→0.50, emission inner radius 1.9→1.55 (halo band thickness +
  rim contact). Only disk-mask changes.
- **E3 streak noise**: polar-stretched noise coordinates
  (radius ×3, phi ×0.35, height via theta) replacing isotropic
  Cartesian sampling for both layers. Only noise sampling changes.
- **E4 lensing strength**: IOR multiplier 2.8/7→2.8/4.5, facing
  black-stop 0.55→0.80, halo tint max 1.35→1.12. Only lens shader.
- **E5 compositor**: none vs minimal (glare subtle + 50px blur
  @0.06 only; blue large-blur @0.015). Only post.
- **E6 combine winners** → candidate hero; render, view, iterate
  once if a single dominant defect remains.

Acceptance criteria (against reference frames above): textured
halo bands above/below silhouette; thin cropped diagonal disk;
hairline photon ring; pure-black interior; arc streaks visible in
disk and halo; front disk only in lower third; no colour wash.

---

## Resolution (experiments E9–E42)

The missing halo was caused by two implementation bugs in the V1 scene,
not by the tutorial method itself. Both are fixed in the current code:

1. **IOR gradient source was instance-local.** The lens material drove
   IOR from Texture Coordinate "Object" Length. On Geometry-Nodes
   realised instances that returns the *source instance's* local
   coordinates (≈1 on every shell), so the IOR gradient vanished and
   no bending occurred. Fixed by driving Length from Geometry
   Position (world), rescaled by `1/lens_scale` to the Lens object's
   local units (`materials.py`). Proven by `diag-glass.png` (solid
   sphere bends correctly) vs the straight-through shells before.
2. **Bounce starvation.** The tutorial's transmission/total = 2×shells
   truncates rays inside the lens on Blender 4.x (each shell crossing
   consumes several bounces). The scene now uses 8×shells
   (`rendering.py`, `validate.py`, tests updated).

With those fixed, the remaining work was lens-mapping calibration.
Radius-band landing maps (stand-in plane emissive by radius) showed
the reference mapping: silhouette (disk-hole landings) to ρ≈0.62 of
the lens disc, hairline ring just inside it, and the back disk
annulus spread across the outer disc — *only* for a much weaker IOR
coefficient than V1 used (0.055 vs 0.4 in our parameterisation, at
32 shells). Stronger settings either fold the annulus into a thin
caustic arc at the disc edge or over-bend into a "glass marble"
image of the rim inside the disc. A smooth GRIN profile at 64 shells
also marbles; the tutorial-shaped profile at 32 shells matches.

Reference proportions were measured from Alaskan FX's Gumroad
product renders (pixel profiles): black silhouette ≈62% of lens-disc
diameter, hairline at ≈56%, halo band ≈38% of disc radius at top,
front band crossing ≈15% of disc radius below centre, disk major
axis tilted ≈6° (roll), ellipse openness ⇒ elevation ≈6°, disc
diameter ≈ frame height ⇒ distance ≈85 at 300 mm, silhouette centre
at x≈0.72 of frame width (camera shift_x −0.20). The final defaults
in `build_blackhole.py` implement exactly this.

Progression of key renders (in `project/experiments/`): E9 first
correct ring after the two bug fixes; E28/E29 first Gumroad-shaped
halo (thick band, navy interior); E35/E41/E42 final tuning
(curve/texture/framing). Remaining known gaps vs the reference:
band texture reads smoother/grooved (per-shell fold lines at
32 shells) where the reference shows irregular streaks, and the
front band's streak contrast is lower. Structure, proportions,
colours and framing now match the reference renders.

**Provenance honesty:** the original tutorial video frames could
still not be retrieved in the sandbox (YouTube egress blocked;
yt-dlp fails on all clients). Validation is against Alaskan FX's
own Gumroad product renders of the tutorial project file, which
show the same scene the tutorial builds. Exact frame-by-frame
acceptance against the video itself still requires the video file.
