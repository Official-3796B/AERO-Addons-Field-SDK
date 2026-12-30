# AERO Addons Field SDK

Create field layouts for **AERO Addons SIM** using a small, cross-platform, self-contained data format. The SDK is an independent authoring tool. It contains no SIM, Marketplace, Depot, or robot firmware source, no account/password data, and no private assets.

A field package describes the geometry of an arena as oriented rectangular objects (goals, obstacles, starting objects, markings) and straight structural segments. The simulator reads geometry to draw its field, test collisions and model distance-sensor visibility. Geometry is independent of robot code and features.

## Quick start

Use Python 3.9 or newer; no dependency installation, PROS setup, API key or network access is required. From the SDK directory:

```sh
python3 aerofield.py validate examples/training-field.json
python3 aerofield.py pack examples/training-field.json my-field.aerofield.json
python3 aerofield.py preview my-field.aerofield.json my-field.svg
```

On Windows, replace `python3` with `py -3` or your installed `python`. Double-click the locally generated SVG to inspect the top-view. Edit the source JSON, then rerun the validation and packaging commands. The output is a UTF-8 JSON file with the `.aerofield.json` extension. Use **Import field** in AERO Addons SIM to select the package, and then verify alignment, robot size, starting positions, sensor heights and physical behavior in the simulation.

Existing outputs are not overwritten unless you explicitly use `--force`. Never open untrusted executable assets from supposed field submissions: field packages are plain JSON, not executables, ZIPs, HTML or plugins.

![Synthetic example](examples/training-field.svg)

The example is **synthetic**; it is intentionally not a representation of a real competition field. It has an obstacle, rotated goal, flat tape marking, and raised open support.

## Included Pinnacle field

[RECF Achieve Pinnacle v4.0 field](fields/pinnacle-4.0.aerofield.json) is included in AERO Addons SIM v0.2.0 and can be imported as a package. [Geometry source, calibration instructions and original preview](docs/pinnacle-4.0.md) explain the 140.40-inch nominal interior, orientation, game elements, and which measurements are approximate.

## Documentation

- [Authoring your first field](docs/authoring.md)
- [Geometry and complete format reference](docs/reference.md)
- [Testing and contributing a field](docs/contributing.md)
- [Machine-readable schema](schema/aerofield-v1.schema.json)
- [Example data](examples/training-field.json) and [packaged field](examples/training-field.aerofield.json)

The standard JSON Schema checks structural types; the SDK validator additionally checks geometry, rotated bounds, duplicate coordinates/identifiers, perimeter duplication, safe strings and file/complexity limits.

## Use from another Python program

Keep this directory on your project's module search path, or install the optional local package in a virtual environment.

```python
from aerofield import load, validate, pack, preview, FieldError

field = load("layout.json")
field["name"] = "Practice layout B"
validate(field)
data = pack(field)   # bytes, suitable for saving in a .aerofield.json file
svg = preview(field) # string, suitable for saving in a .svg file
```

## Tests

```sh
python3 -m unittest discover -s tests -v
```

The SDK deliberately limits representation to safe declarative approximations. It is not a physics engine or an official game specification. All field dimensions and movable object positions must be verified against official specifications and real-world setups. A map showing obstacles does not independently prove a robot's real-world absolute pose or competition performance.

Project credit: Bird’s Aren’t Real (RECF Team 3796B).
