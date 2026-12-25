# Finishing a lensed disk from a moving Cycles plate

## Inputs and coordinates

`scripts/finish.py` reads the provided 120-frame Cycles clip or a folder of PNGs from `animate.py`.
Use 16:9 frames, 1 through 120, in order. It keeps a 640x360 luminance field per frame, not 120 HD
RGB buffers. The full-size procedural pass in `scripts/detail.py` samples each field twice: for broad
emission and a high-pass residual. The latter carries the rotating volume texture into the new image.
No stills, labels, comparison markers or UI get composited into the result.

This is a 2D optical finishing rig for this shot. It does not re-trace the rays at 1080p. The source
defines the volume motion. Shape, detail and lighting in the final have independent art direction.
The plate controls alone will not change the final silhouette or haze. If you need a different viewpoint,
rebuild in Blender and use the retargeting procedure below.

All distances below are in a virtual 640x360 sensor plane; the raster scale is `output_width / 640`.
`u` is along the projected disk, positive right. `v` is perpendicular to it, positive down.
They use a clockwise coordinate basis for a band that rises to the right:

```text
x = (column + 0.5) / scale - 462.05
y = (row    + 0.5) / scale - 184.00
u = x cos(roll) - y sin(roll)
v = x sin(roll) + y cos(roll)
r = hypot(u, v)
```

Roll is 11.7 degrees. The fitted reference rim has radius 114.02. The old plate's center is
(465.92, 174.88) in the same pixel-edge convention, with initial radius 106.56. The old camera narrows
from 12.55 to 12.20 units. `set_plate` cancels that scale change before `sample` maps the desired disk
coordinates to the old image. Wrong center, forgetting the half-pixel offset or applying the push twice
can make a second rim or make the disc drift relative to its glow.

For an embedded player on tall or extra-wide displays, generate a registered overscan still:

```bash
python scripts/finish.py --still 1 --overscan --width 864 --out overscan.jpg
```

This is an optional 1728x1728 backdrop. Align its central 864x486 rectangle with the 16:9 movie and
feather the edges of the video into the extra field of view. Neither the still nor the player controls
are part of the exported video. The extra field is inferred, not additional Cycles footage.

## Recreate the four local edits

1. **Strands.** `UPPER` and `LOWER` are graded radial cross sections, not RGB samples of a still.
   The top has a broad core near r=150..165, a lower lane near 180 and fainter fibers around 200..214.
   The far side flares as `v` approaches zero. The lower image narrows as it passes below the foreground.
   Measure spacing across the stream and use a much longer correlation along the stream. Tangential
   advection plus a small radial bend keeps the filaments curved. Do not sharpen the whole frame: that
   creates ringing against the sky and block edges on a compressed plate.
2. **Vapor.** `wisps` bends the flow field over several length scales before sampling increasingly fine
   noise. `far_side` blends a plume into the descending arc. Increase `--smoke` for breakup, adjust
   `crest` for the height of the rim, and change the tail envelope for how far the disk reaches left.
   Preserve the gap between the backlit wisp and the front. Make the leading edge more disordered than
   the underside. If it looks like fire, reduce the coordinate bends before lowering brightness.
3. **Contact light.** `photon_ring` separates the narrow core, broad dim halo and localized glint.
   The glint dies away from `v` near zero and peaks at the two intersections. The lower core fades
   into the foreground. Change `--glint`, not global bloom, when only the spot needs to be brighter.
4. **Shadows.** `underside` attenuates the returning image in slivers at v=36..80, with irregular edges
   from foreground flow. Multiplication rather than an opaque stripe keeps luminous strands between
   the dark lanes. Both intersections share one coordinate system. The foreground and upper arc must
   not darken when testing `--shadows 0` against `--shadows 1`.

The front ridge in `NEAR` is brightest near v=14, with a softer, warmer skirt. The fourth-power
combination in `render` keeps overlapping hot regions from doubling. A soft highlight knee retains
color in bright material. `colors()` grades the resulting signal, not a physical temperature. Add
the small bloom, ring and blue illumination separately. Dither is fixed to the sensor, not regenerated
on each frame. These controls are calibrated to this color pipeline, not to Blender's linear sockets.

## Motion and frame timing

The default loop uses 102 source-frame intervals plus an 18-frame overlap. The output still has 120
distinct frames. At the handoff, two phases of the moving flow use exactly the same focus value and a
smooth interpolation with zero endpoint slopes. The lens therefore stays single while the texture
wraps. Index `i` runs from 0 to 119; never append frame 0 as frame 120. A full cycle lasts 5 seconds.
With `--no-loop`, the plate plays once from start to finish with a one-way 1.8% push. This is preferable
for matching an editor's cut. The film is silent in both cases.

The script streams packed RGB to FFmpeg. The input rate is set **before** `-i`; the output is BT.709
YUV 4:2:0, H.264, short GOP for scrubbing and fast-start MP4. Change `--crf` to trade file size for
texture fidelity, not to change timing. Keep widths multiples of 32 for even dimensions at 16:9.

## Retargeting and quality checks

1. Hold the plate at frames 1, 60 and 120. Fit the exposed rim, ignoring the glow and crossings. Use
   the centers and radii to update `set_plate` and `sample`. Recheck the roll from the bright band.
2. Match the output center and halo radius. If several optical parameters change, rebuild the `UPPER`,
   `LOWER` and `NEAR` profiles in those coordinates. For a different camera angle also replace the
   upper flare and lower compression functions. This isn't a general video filter.
3. Check the full image at 640x360, then inspect strands at native resolution. At sensor resolution
   useful checks are x=220..350/y=20..165 (arc), 25..185/180..290 (smoke), 332..360/180..220 (glint),
   320..373/245..306 and 577..633/186..251 (shadows).
4. Check frames immediately before and after the wrap as well as at the midpoint. No new cloud seeds,
   visible brightness pulse, repeated held frames or second rim should appear. The shadows should move
   more gently than the dust. Compare the finished file, not only the pre-encoding RGB buffers.

```bash
ffprobe -v error -select_streams v:0 -count_frames \
  -show_entries stream=width,height,avg_frame_rate,duration,nb_read_frames,pix_fmt gargantua.mp4
ffmpeg -i gargantua.mp4 -vf 'fps=2,scale=480:270,tile=2x5' -frames:v 1 checks.jpg
```

Expected for the default: 1920x1080, `24/1`, `5.000000`, 120, `yuv420p`. A contact sheet is useful for
framing, not proof of motion smoothness. For a bottleneck, test 640 first. At 1920 each frame needs
several hundred MB of working memory. Avoid parallel render jobs on a small machine.