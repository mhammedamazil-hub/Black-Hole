# Lighting, camera, rendering & compositing

## Lighting — deliberate none

The tutorial deletes the default light and sets the **World to
absolute black** (strength 0). There are no light objects: the
accretion disk is a self-emissive volume (it lights itself and,
through refraction, the lens interior), and a pure-black world is
what makes the silhouette read. Our builder does the same;
`lighting.add_optional_point_light()` exists only for experiments
and is **not** called by the default build. Validation asserts
zero light objects.

## Camera (exact where narrated)

- **Focal length 300 mm** — "telescopic": at astronomical
  distances even nearby objects need a telescope, and the long
  lens removes perspective exaggeration. Exact.
- Distance ≈185 units, elevation ≈8°, looking at the origin
  (estimated framing, see scene-construction.md).
- Clip start 1 / end 1200 (tutorial: "adjust clip start/end").

## Render settings (Cycles, CPU by default)

| Setting | Value | Source |
|---|---|---|
| Engine | Cycles | exact (GPU in tutorial; CPU for CI/headless) |
| Samples | 128 (`final` profile) | exact |
| Adaptive sampling threshold | 0.1 (0.5 acceptable for animation) | exact tip |
| Denoising | render-layer denoiser ON (not a compositor denoise node) | exact tip |
| Light paths: Total / Transmission | **128 / 128** = 2×64 shells | exact, critical |
| Volume bounces | 4 | our choice (tutorial silent) |
| Volume step rate | **0.1** | exact |
| Volume max steps | **64** | exact |
| View transform / look | Filmic / Medium High Contrast | exact (falls back gracefully on AgX-only builds) |
| Resolution | 1920×1080 (`final`) | tutorial renders HD final pass |

Profiles (`build_blackhole.PROFILES`): `test` 320×180·8 shells·8
spp (CI smoke), `preview` 854×480·16·16, `final` 1080p·64·128.
**Honesty:** our committed release PNG was rendered at
960×540·32 shells·32 spp on a 2-core CPU sandbox (the `final`
profile is unchanged in the saved .blend; the exact release
command is printed in the GitHub release notes). A 64-shell
1080p/128-spp CPU frame is a multi-hour job — on GPU it is the
tutorial's "renders pretty quickly".

## Compositor (legacy node API, Blender ≤4.4)

Exact stack from the tutorial's closing section:

1. **Glare** — Streaks, Quality High, Colour Modulation **0**,
   Mix low (we use −0.85 = mostly image), Threshold raised to 1.0
   (tutorial: "lowered"; ours tuned so only the photon ring
   streaks), Fade ~0.9.
2. **Blur (Gaussian) ≈50 px** → Mix(ADD, Factor **~0.1** → we use 0.06) — tight bloom.
3. Duplicate: **Blur ≈750 px** → **Hue/Saturation** (hue rotated
   until the orange bloom goes blue) → Mix(ADD, 0.045) — wide
   volumetric halo.
4. → Composite + Viewer. Blur sizes scale with resolution
   (50/750 px are the tutorial's 1080p values).

Sizes/factors are resolution-scaled in code
(`rendering.setup_compositor`). On Blender ≥5 the legacy
compositor is gone; the builder warns and renders raw — pin
4.2 LTS for the exact look.
