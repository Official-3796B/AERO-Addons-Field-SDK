# Geometry and format reference: schema version 1

Package filename: `<name>.aerofield.json`. Encoding: UTF-8. Maximum assembled package: 2 MiB. No extension/plugin code, archive, filesystem path or URL to download. Optional embedded PNG artwork is strictly bounded declarative data. Source/provenance strings are data only. The package is an ordinary JSON object; the schema is `schema/aerofield-v1.schema.json`. Validate with the offline SDK even when a generic JSON Schema validator succeeds.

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
| `artwork` | optional object | Full-field image, fitted to interior width/height, presentation only. |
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
| `physics` | Optional closed object. No property means the existing fixed/decorative behavior. See below. |
| `appearance` | Optional closed object: required `shape` (`box`, `pin`, `cup`, `goal`, or `roller`) plus optional `accent_color` in `#RRGGBB`. Uses the element's footprint, rotation and base `color` for top-view art only. |
| `artwork` | Optional PNG fitted to the entire parent envelope; image top follows local +Y and rotates with parent. |
| `hitboxes` | Optional 1–16 static, local oriented rectangles. Replaces the default envelope for collisions and rays; inherits parent's height and flags. |

### Artwork and child geometry

An artwork record contains exactly required `png_base64` (canonical RFC 4648 base64 of an ordinary PNG) and optional `opacity` (0–1 inclusive, default 1). It may describe the entire field or an element. Per image: 768 KiB decoded maximum, 1–2048 pixels per axis. Across one field: maximum 32 images, 16,777,216 aggregate pixels and 2 MiB packaged JSON. Structural PNG checks include signature, IHDR, legal format, chunks, CRC, contiguous image data and terminal IEND. Only IHDR, PLTE, IDAT, IEND, tRNS, sRGB, gAMA, cHRM and pHYs chunks are admitted, with bounded ancillary lengths. Animated PNG, unknown chunks and compressed metadata are unsupported. Raster decoding is a separate, failable renderer operation. No references, URI fields, scripts or image-driven collision. The CLI `embed-png` accepts local regular PNG files.

Each `hitboxes` entry contains exactly `x`, `y`, `width`, `length`, and `rotation`. Positions/angle are local to the parent center (same +Y clockwise convention), with all corners within its bounds; full positive extents in inches. Child world heading is parent heading plus local heading. Static children cannot change height/flags independently of their parent; use separate elements for those. At least one of `solid` and `sensor_visible` must be true. Dynamic elements cannot carry child hitboxes. The sum of active rectangles across the field cannot exceed 512; a normal active element counts as one and a compound counts all its children. See [the CAD tracing guide](cad-authoring.md) for examples and the drawing tool.

### Physics descriptor

When included, **all four keys** are required. They belong on an element, never on a segment or the field root.

| Key | Units / range | Meaning |
|---|---|---|
| `body` | `static` or `dynamic` | A static element stays anchored. A dynamic element starts at the authored pose and can be displaced by planar contact; requires `solid:true`. |
| `mass_lb` | pound-mass, finite, >0 and ≤10000 | Mass of the whole movable object, not a force or density. A static body remains immovable for every allowed mass. |
| `friction` | dimensionless 0–1 inclusive | Floor drag (sliding and angular resistance), not a replacement for a rubber contact-material model; tune by comparing travel after release. |
| `restitution` | dimensionless 0–1 inclusive | Normal rebound against a fixture. A pair of movable bodies uses the smaller coefficient. This is not a motor gain. |

Maximum 64 dynamic elements across the package. Independent of body type, rays use the `sensor_visible` and `z_min`/`z_max` flags; art is not sensor geometry. Static hitboxes replace their parent collision/ray footprint. Old fields without either descriptor retain the previous behavior. Older strict readers reject the new keys; if you ship a legacy version, publish it separately and label any lost behavior.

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

The automatic perimeter is a closed bounding rectangle. The kind `perimeter` is reserved for generated walls. Boxes/segments marked `solid` can obstruct the simulated robot footprint regardless of visual colors. The planar collision approximation is not full 3-D contact (e.g. driving under an overhead element). For an overhead support intended not to block the robot, mark it non-solid and set its heights for sensor rays; validate the result in SIM. The distance sensor's height determines whether it can intersect the shape's vertical range. A ray missing every visible obstacle continues toward the perimeter or exceeds its configured maximum range.

These two flags are deliberately independent:

| solid | sensor_visible | Intended approximation |
|---|---|---|
| true | true | Physical obstacle expected to return range measurements. |
| true | false | Obstacle excluded from the distance-sensor model. |
| false | true | A sensor-visible structure without planar collision, e.g. elevated rail. |
| false | false | Flat marking, decorative region, or nominal nonblocking movable object placement. |

This data format is intentionally simple, deterministic, and safe to validate offline. Its opt-in body properties describe approximate planar motion, not predicted scores, grasping, lift, tip-over, stacking, or arbitrary meshes. See the [step-by-step modeling guide](modeling.md). A matched simulator estimate is not measured real-world ground truth.

## Integration

`validate(dict)` raises `FieldError` on invalid input. `decode(bytes)` strictly parses and validates UTF-8 JSON. `load(path)` reads only a regular local file up to 2 MiB and validates. `pack(dict)` validates and returns deterministic, sorted-key UTF-8 bytes with final LF; `preview(dict)` produces a static top-down SVG string. None perform network or firmware operations. Keep using `validate` before trusting or distributing the field package.
