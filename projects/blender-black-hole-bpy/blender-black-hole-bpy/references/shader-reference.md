# Shader reference

Node-for-node mapping. **Exact** = value spoken in the tutorial.
**Est.** = shown on screen only, or rebuilt equivalent (flagged).

## LensMaterial (surface: Refraction BSDF, Roughness 0)

| Node | Settings | Origin |
|---|---|---|
| Texture Coordinate (Object) → Vector Math **Length** | `L` | exact |
| Math Subtract **1.4** → Math Maximum **0.05** (clamp) | avoids `(-x)^-0.5` NaNs inside r<1.4 | 1.4 exact; clamp added |
| Math Power **−0.5** | bend ∝ 1/√(L−1.4) | exact |
| Math Subtract 0.55 → Multiply **2.8/7** | normalisation (below) | 2.8 exact |
| Layer Weight (**Blend 0.9**) → ColorRamp (0→0.55 grey, 1→white) → Multiply (excess IOR) | kills silhouette edge artefacts | 0.9 exact; stops est. |
| Math Add 1 → Refraction **IOR** | IOR ≈ 2.57 @ horizon… ~1.02 @ outer shell | — |
| Map Range (L: **2.37→4**, out 1→1.35) → CombineXYZ → Refraction **Color** | photon-ring halo tint | 2.37/4 exact; 1.35 est. (2.5 blew out) |

**About the IOR tail.** The narration runs: *divide by the shell
amount → add 1 → power 2 → ×2.8 → duplicate power 1.74 → ×22*.
Taken literally with shell count 64 that yields IOR≈3.8 at the
outer shell as well as the centre (no falloff), which contradicts
both the stated intent ("bend more intensely toward the center")
and the on-screen result. We therefore keep every narrated
constant (1.4, −0.5, 2.8) and rebuild the *normalisation*:
`IOR = 1 + (2.8/7)·(max(L−1.4,0.05)^−0.5 − 0.55)·facing`.
Tune the `/7` divisor if you want stronger/weaker lensing.

**Bounces (critical):** Transmission = Total = **2 × shell_count**
(exact: 128 for 64). Anything less shows the tutorial's dark
banding lines.

## EventHorizonMaterial

Emission (black, **Strength 0**) → Surface. Exact.

## StandinDiskMaterial

Checker (Object coords, Scale 5) → Emission (1.0). Tutorial-exact
in spirit; debug geometry only, hidden in final renders.

## AccretionDiskMaterial (volume only; surface unconnected)

Output Volume = `AddShader(Emission volume, Absorption volume)`.

### Shared mask stack (×2: emission & absorption)

1. **Radial donut mask**: TexCoord(Object) → VectorMath Length →
   MapRange (emission 1.9→9.5 est., absorption →13 est.; tutorial
   "…to about 10") → **FloatCurve** donut
   `(0,0) (0.08,.55) (0.2,1) (0.5,.45) (0.85,.12) (1,0)` (est.).
2. **Height mask**: SeparateXYZ Z → MapRange(FromMin/FromMax from
   the **Thickness** group: `Min = −Value`, `Max = +Value`) →
   FloatCurve bell `(0,0) (.35,.85) (.5,1) (.65,.85) (1,0)`.
   Emission thickness **0.30**, absorption **0.18** (est.; tutorial
   starts at 0.1 and grows the value several times).
3. Mask = radial × height.

### Spiraling group (rebuilt; inputs Vector, Twist, Spiral, Rotation Offset)

```
Vector ─ VecMath Multiply (1,1,2)            # flatten, exact
       ─ SphericalCoordinates ─ Radius ────────────────┐
                            ├─ Theta ─ Power(Twist) ───┤
                            └─ Phi ─ Add( Spiral·map(Radius^0.5,0..5→0..1),
                                          RotationOffset )
       ─ CartesianCoordinates ─ Vector out
```
Twist default **−1.2** (exact). Spiral amount **4.5** (est. from
"anywhere from zero to five"). Two instances: emission offset 0.0,
absorption offset 1.7 (rotation randomisation, exact technique).

### SphericalCoordinates / CartesianCoordinates groups (rebuilt)

Spherical: `r=|v|`, `θ=atan2(√(x²+y²), z)`, `φ=atan2(y,x)` (Math
nodes + SeparateXYZ). Cartesian: `x=r·sinθ·cosφ`, `y=r·sinθ·sinφ`,
`z=r·cosθ` (CombineXYZ). These replace the creator's downloadable
groups (unretrievable in the sandbox) with the same maths described
in the narration.

### Noise detail (per layer)

Spiraled coords → [Z-compress ×6 for absorption only (exact)] →
large noise (Scale 4.0 / 2.4, Detail 2) × small noise
(Scale 25 / 12, Detail 6/5) → Power 1.2 → +floor 0.03 → ×2.2 gain
(our gain stage; without it the product sits at the floor and the
detail vanishes). Musgrave Multi-fractal in the tutorial;
**Noise Texture** on Blender ≥4.0 (Musgrave node removed — the
builder tries `ShaderNodeTexMusgrave` first, falls back cleanly).

### Emission volume

Density = mask × noise × **strength 9** (tutorial: ×25 before
absorption; ours needs less because of the gain stage + path
length at grazing angles). Colour = ColorRamp on radial map:
white-gold → orange → deep red ("gold and red", exact words;
stops est.).

### Absorption volume

Density = mask × noise × **1.5**; Colour dark brown
`(0.12, 0.04, 0.008)` (exact description). Wider (→13) and thinner
(0.18) than emission, Z-compressed noise — all exact techniques.

## Thickness group

`Value` in → `Min = −Value`, `Max = +Value` out, exactly the
tutorial's grouping trick so one exposed value re-aims a Map Range.
