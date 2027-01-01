# Trace a CAD layout or custom image

SDK 1.2.0 adds an offline [Field Studio](../tools/field-editor.html), image embedding and static compound hitboxes. A field package still contains plain declarative JSON. Neither artwork nor a CAD file executes or generates robot code.

## 1. Prepare a calibrated reference

- In your CAD tool, switch to a true perpendicular **orthographic top** view (not perspective or isometric). Hide robot/preloads, measurements, editor chrome and any logos or assets you cannot redistribute.
- Export or screenshot your own field layout as PNG. Crop exactly to its *inside* rectangular boundary; the image's top is field +Y, its right +X. Rotate/flip it into this convention before import. Keep the PNG aspect ratio equal to measured field width ÷ length. Rectified scale is essential.
- Measure the interior dimensions in inches using the assembly, not the image's pixel size. If a 96×72 inch field uses 1920×1440 px, each inch equals 20 px on both axes. Inspect two known spacings in the horizontal and vertical directions to verify scale; rounded PNG pixels can still introduce small errors.
- Use an image with no perspective, no margins and no shadows covering edges. Each PNG must be at most **2048×2048**, **768 KiB** decoded, ordinary non-animated PNG with valid structural chunks/checksums. Prefer an export without embedded metadata, color profiles, text or animation; the direct CLI validator permits only IHDR, PLTE, IDAT, IEND, tRNS, sRGB, gAMA, cHRM and pHYs. No SVG, JPEG, HTML, remote URLs, ZIPs or CAD macros. Field Studio strips unsupported ancillary metadata (without decompressing it) from a local upload and re-encodes the raster when it fits; animated or structurally invalid PNGs are rejected. Direct CLI embedding requires a PNG already compliant with the strict chunk allowlist. Resize/compress an oversized PNG locally; retain the original CAD separately.
- For each object, take a separate top-down image cropped to its complete width × length envelope; transparent background helps reveal openings. At zero orientation, image top is local +Y. Never rotate the PNG independently from the collision model. Accurate dimensions and offsets come from measurement or CAD geometry, not from a picture alone.

## 2. Draw it with Field Studio

Download/unpack the actual SDK repository or its release bundle. Open the local file `tools/field-editor.html` in a current browser (double-click). This is a single self-contained HTML file; nothing is uploaded, installed or fetched. The GitHub file-view page displays HTML source; open the downloaded file instead.

1. Enter field name, season, actual interior width/length and source.
2. Choose **field PNG**, if desired. The image is stretched to the calibrated interior; check aspect ratio yourself. Adjust its opacity so you can trace edges. It is only a drawing reference and visual layer.
3. Select **Draw object** and drag across the enclosing rectangle of a solid obstacle, goal, wall or other field object. Assign its ID, kind, center, width, length, orientation, color and measured height in the inspector. Heading is clockwise from +Y. Choose whether it blocks the chassis and/or is visible to the distance sensors.
4. Use **Select / move** to click and drag an existing object. The inspector enables exact numeric adjustments including rotation. Keep the entire rotated envelope within the field.
5. For a static goal with an opening, select that parent rectangle and choose **Draw child hitbox**. Draw each rail/wall separately inside the parent's coordinate system. The child boxes replace the parent's collision/ray rectangle, so a true opening remains traversable if wide enough. Child positions/angles are relative to the parent. Use the numeric inspector for exact local geometry. Delete a bad child with **Delete child**; if you remove the last child, the original full envelope becomes active again.
6. To attach per-object artwork, select the object and **Choose local PNG**. This image follows its parent. It affects only rendering. Set material parameters for movable objects when needed, but use a single rectangular dynamic envelope; dynamic compound bodies are intentionally unsupported. Measure height independently for collision/ray flags.
7. Save `.aerofield.json`. Validation rejects invalid positions/rotations/limits; the editor is for authoring new field packages, not opening and modifying arbitrary existing JSON. Keep the exported source and your measurements. To edit a previously exported package use your regular JSON editor and CLI validator.

The parent outline is your visual envelope. Amber rectangles show actual child hitboxes. A visual-only object with both flags false cannot have hitboxes. The editor has no automatic CAD reconstruction, and a PNG's pixels never become collision geometry.

## 3. Use the CLI instead of drawing

As a reproducible example, the included [fictional CAD tracing lane](../examples/cad-traced.aerofield.json) has a background artwork grid, one rotated open goal, three local hitboxes and an independently cropped transparent goal PNG. See the [generated preview](../examples/cad-traced.svg).

Embed your own field image directly:

```sh
python3 aerofield.py embed-png my-layout.json local-field.png my-with-art.aerofield.json --opacity 0.8
python3 aerofield.py embed-png my-with-art.aerofield.json local-goal.png my-complete.aerofield.json --element open-goal
python3 aerofield.py validate my-complete.aerofield.json
python3 aerofield.py preview my-complete.aerofield.json my-complete.svg
```

`--element` is the exact existing ID, never an image filename or a kind. By default the command embeds full-field art. It copies bytes of a local regular PNG into `artwork.png_base64` using canonical base64; no additional file is required when distributing the package. Add/adjust `opacity` (0 transparent, 1 opaque, omitted defaults to 1). Each image retains no external path. The CLI never executes embedded data.

A compound example (the parent will be drawn at a field heading of 10° but has local U-shaped rails):

```json
{
  "id": "open-goal", "kind": "obstacle",
  "x": 0, "y": 12, "width": 24, "length": 20, "rotation": 10,
  "z_min": 0, "z_max": 8, "solid": true, "sensor_visible": true,
  "hitboxes": [
    {"x": -10.8, "y": 0, "width": 2.4, "length": 20, "rotation": 0},
    {"x": 10.8, "y": 0, "width": 2.4, "length": 20, "rotation": 0},
    {"x": 0, "y": 8.8, "width": 19.2, "length": 2.4, "rotation": 0}
  ]
}
```

All four corners of every rotated local child must stay inside the parent rectangle. The parent position and rotation affect all children. The static children inherit the parent's `solid`, `sensor_visible` and height flags. If different parts need different heights or sensing flags, author distinct static elements (not children). Draw as few boxes as practical; max 16 per object and 512 collision/ray-active rectangles overall, counting normal active elements as one each. Perimeter and segments retain their existing independent handling. Up to 32 PNGs, 16,777,216 aggregate pixels and 2 MiB whole packaged JSON. Because base64 expands bytes, use small PNGs or procedural shapes for most art.

## 4. Compare visuals against actual simulation

- Run `python3 aerofield.py validate your-field.aerofield.json`. The validator checks geometry, schema, bounded artwork structure and checksums, not the pixel stream's decoded visual content or official measurements. SIM can additionally fail image decoding; never trust stale or corrupt artwork.
- Generate a preview to check axes, rotations, art alignment and child outlines. Run a straight-through and angled path into the opening using a sized rectangular chassis in SIM. It should not hit the empty interior, but must not pass through a side/back rail. If the robot is larger than the opening, a collision is expected.
- Mount a distance sensor below the rail top and one above it. Verify a ray through the open side sees through, while a ray toward a rail at its height can hit it. Compare with the reference measured CAD distances.
- Test with artwork absent/opacity zero: motion and distance results must be identical. The camera does not model optical recognition and SVG/PNG never alter physics. Check any race or mirror transforms by moving to a known measured point.
- Keep approximate geometry labeled `approximation:true`; calibrate mass/friction and sensor setups with real practice measurements before drawing conclusions. No 3-D mesh physics, stacking or CAD STEP/STL ingestion is implied.

Existing schema-1 fields remain valid. Artwork and hitboxes require Field SDK 1.2.0 and a compatible newer SIM build; older strict versions reject these properties instead of ignoring collisions. Export an independently labeled legacy package only if you intentionally accept the lost detail.
