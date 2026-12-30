# Geometry and format reference: schema version 1

Package filename: `<name>.aerofield.json`. Encoding: UTF-8. Maximum assembled package: 2 MiB. No extension/plugin code, embedded image, archive, path or URL to download. Source/provenance strings are data only. The package is an ordinary JSON object; the schema is `schema/aerofield-v1.schema.json`. Validate with the offline SDK even when a generic JSON Schema validator succeeds.

## Top level

| Property | Type | Meaning |
| --- | --- | --- |
| `schema_version` | integer 1 | Required. Other versions are unsupported. |
| `name` | text, 1–128 characters | Human-readable field name. |
| `season` | text, 1–64 characters | Game, season or practice label. |
| `width` | finite number, >1–2000 | Interior X extent, inches. |
| `height` | finite number, >1–2000 | Interior Y extent, inches. |
| `source` | text, 1–512 characters | Source citation, measured layout, provenance and assumptions. Never interpreted as a URL/resource to retrieve. |
| `approximation` | boolean | `true` whenever the field geometry is approximate or unverified. |
| `elements` | array, 0–512 | Filled oriented rectangular bounding boxes. |
| `segments` | array, 0–1024 | Straight-line structural supports/walls. |
| `metadata` | optional object, ≤32 values | Descriptive notes, revision/date, author, etc. Flat scalar values (printable strings ≤512 chars, finite numbers within ±1e9, booleans). |

Unknown fields are rejected. IDs, kinds and metadata keys are 1–64 ASCII characters matching `[A-Za-z0-9_][A-Za-z0-9_.-]*`. Text requires printable characters and no surrounding whitespace. Numbers cannot be NaN, infinity, strings or booleans. Duplicate JSON object keys are invalid.

## Rectangular element

All properties required unless marked optional:

| Property | Meaning |
| --- | --- |
| `id` | Stable, unique own object identifier (case-insensitive uniqueness enforced by SDK). |
| `kind` | Descriptive identifier for the object category. |
| `x`, `y` | Center in field coordinates, inches. |
| `width` | Full width along local X in inches, >0 to 2000. |
| `length` | Full length along local Y in inches, >0 to 2000. |
| `rotation` | Clockwise angle in degrees from +Y, −360 to +360. |
| `z_min`, `z_max` | Bottom and top height above floor, 0–144 in, z_max ≥ z_min. |
| `solid` | Whether represented footprint participates in planar collision. |
| `sensor_visible` | Whether the surface participates in simulated distance rays. |
| `color` | Optional sRGB `#RRGGBB` string; presentation only. |

At rotation θ, transform local point (u,v) to field coordinates:

```text
X = x + u cos θ + v sin θ
Y = y - u sin θ + v cos θ
u = ±width/2, v = ±length/2
```

Angles are degrees in JSON; convert to radians before evaluating trigonometric functions. All four corners must be within the interior boundaries (tolerance 0.000001 in for floating-point rotation). Coordinates and rotations follow the heading convention used by the robot simulator.

## Segment

| Property | Meaning |
| --- | --- |
| `kind` | Descriptive category identifier. |
| `x1`, `y1`, `x2`, `y2` | Distinct endpoints in inches; all inside/on the boundary. |
| `z_min`, `z_max` | Bottom/top height (0–144 above the field floor, ordered). |
| `solid` | Participate in rectangular-envelope/segment collision geometry in the planar simulator. |
| `sensor_visible` | Participate in distance-ray intersections. |
| `color` | Optional sRGB `#RRGGBB`. |

No duplicate segments with identical endpoints/elevation (endpoint order doesn't matter). A segment can terminate at a wall but must not duplicate the entire automatic perimeter or run along it. Straight supports have zero geometric thickness in the record; for thick walls use rectangles.

## How simulation uses geometry

The automatic perimeter is a closed bounding rectangle. Boxes/segments marked `solid` can obstruct the simulated robot footprint regardless of visual colors. The planar collision approximation is not full 3-D contact (e.g. driving under an overhead element). For an overhead support intended not to block the robot, mark it non-solid and set its heights for sensor rays; validate the result in SIM. The distance sensor's height determines whether it can intersect the shape's vertical range. A ray missing every visible obstacle continues toward the perimeter or exceeds its configured maximum range.

These two flags are deliberately independent:

| solid | sensor_visible | Intended approximation |
|---|---|---|
| true | true | Fixed physical obstacle expected to return range measurements. |
| true | false | Fixed obstacle excluded from the distance-sensor model. |
| false | true | A sensor-visible structure without planar collision, e.g. elevated rail. |
| false | false | Flat marking, decorative region, or nominal nonblocking movable object placement. |

This data format is intentionally simple, deterministic, and safe to validate offline. It does not define force transfer, object movement, scoring, occluded visual meshes, lighting or material physics. A matched simulator estimate is not measured real-world ground truth.

## Integration

`validate(dict)` raises `FieldError` on invalid input. `decode(bytes)` strictly parses and validates UTF-8 JSON. `load(path)` reads only a regular local file up to 2 MiB and validates. `pack(dict)` validates and returns deterministic, sorted-key UTF-8 bytes with final LF; `preview(dict)` produces a static top-down SVG string. None perform network or firmware operations. Keep using `validate` before trusting or distributing the field package.
