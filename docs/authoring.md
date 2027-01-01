# Authoring a field

This workflow starts with a measured or documented layout and ends with a validated field file that the SIM can import.

## 1. Plan and gather dimensions

Gather the interior width and height of the actual field (inches), the season/game name, and your source. A nominal 12 ft field may have less than 144 inches of usable interior space; use *inside* wall-to-wall measurements, not the outside edge of foam tiles or perimeter hardware.

Record objects independently: center (x,y), orientation, full dimensions (width,length) and vertical extent (bottom/top height above the floor). For a support that's only a rail, use a segment with two measured endpoints and a vertical range rather than painting a whole filled rectangle.

Use reputable documentation, your own measured data or sources you may redistribute. If the data is not verified, mark `approximation:true` and explain the assumptions in source/metadata. Do not copy restricted CAD files or copyrighted drawings into the package. Images are optional: see the [offline CAD drawing workflow](cad-authoring.md) to use your own calibrated field or object PNGs.

## 2. Work in the SIM coordinate system

Stand at the center and define field +X as right and +Y as up on the top-down view. The center is (0,0); left/bottom walls have negative coordinates. Headings use compass convention: +Y is 0°, +X is 90°, −Y is 180° and −X is 270°. At rotation 0°, a rectangle's width runs along +X and length along +Y.

For an interior 96×96 in field:

- bottom left = (−48,−48)
- top right = (+48,+48)
- center = (0,0)
- a 10×20 in goal centered at (30,0) occupies x=25..35 and y=−10..10 when unrotated
- rotating that goal 90° puts its 20 in length along X, x=20..40 and y=−5..5.

If measurements come from a bottom-left origin (e.g. a measuring tape running east and north), subtract half of the interior width and height. For pixel-based measuring from a **top-left** origin, scale based on interior dimensions, subtract half-width from X, and invert Y. For more on orientation and exact corner formula, see [the reference](reference.md).

## 3. Author data

Copy `examples/training-field.json` to a new file, or start small:

```json
{
  "schema_version": 1,
  "name": "Measured practice arena",
  "season": "Practice",
  "width": 96,
  "height": 96,
  "source": "Measured by author; dimensions in inches; geometry approximate.",
  "approximation": true,
  "elements": [],
  "segments": []
}
```

An empty object array is valid: the simulator supplies all four solid, visible field perimeter sides automatically. Do not add those sides again as segments.

Add each physical obstacle as its own rectangular element. For example, to add a fixed obstacle centered 14 in right and 8 in forward from the origin:

```json
{
  "id": "low-barrier",
  "kind": "obstacle",
  "x": 14,
  "y": 8,
  "width": 4,
  "length": 20,
  "rotation": 0,
  "z_min": 0,
  "z_max": 6,
  "solid": true,
  "sensor_visible": true,
  "color": "#8799AE"
}
```

Paste that object into `elements`. For multiple objects separate the JSON objects with commas; do not leave trailing commas. Use a unique descriptive ID. Use meaningful kinds such as `goal`, `loader`, `roller`, `pin`, `cup`, `tape`, or `obstacle`. The string is a label, not executable logic. Flags, not the label, govern collision and sensor participation.

For a flat marking visible only on the map: `z_min:0`, `z_max:0`, `solid:false`, `sensor_visible:false`. For a loose piece that should move in a supported simulator, use a solid rectangular element with an explicit dynamic body. For a start marker only, keep it nonblocking and sensor-invisible. [Modeling a push lane](modeling.md) explains the choice, artwork, material parameters and contact tests.

Complex shapes (curves, rounded goals, ramps) may be approximated with multiple boxes/segments. Prefer the smallest number needed for the desired collision and range approximation. Overlapping collision geometry should only be present when a real obstacle has multiple pieces. Do not use visual blocks to fill an open structure.

## 4. Validate and inspect

```sh
python3 aerofield.py validate layout.json
python3 aerofield.py preview layout.json layout.svg
```

Check every corner, orientation, scale and color. The preview draws geometry in the same axes as SIM. A dashed outline means a shape is sensor-invisible, not physically absent. Flat translucent marking vs obstructing solid fill communicates the collision flags. SVG is only a preview, not an imported field asset. It does not show all vertical structure: inspect the z-values separately, and test rays at the configured sensor height in the SIM.

Validator errors identify the object and bad property. Fix all errors; do not bypass the validator.

## 5. Package and try in the SIM

```sh
python3 aerofield.py pack layout.json layout.aerofield.json
```

The package contains the validated geometry only. No script, private Depot record, password or remote asset is required or supported. Optional self-contained PNG art can be embedded with the SDK. Use AERO Addons SIM's field import control to open this package. Start with simple forward and turn traces from an open part of the field, then compare collision/range behavior at known positions. If a range sensor should see over a low obstacle, check the sensor's mounting height against `z_max`. Test both positive and negative headings, including diagonal approaches.

Keep your source JSON, pack output, source measurements/provenance and a preview. For a revised layout change metadata revision and rerun validation. To share, deliver the package file; optionally include preview and provenance as **separate** files. If distributing a field built from official specs, identify it as an independent simulation approximation unless verified and approved.
