# Pinnacle 2026–27 (RECF Achieve, manual v4.0)

This package is an independently drawn practice simulator reference based on the current setup, not an official RECF field file, CAD survey, scoring engine, or certified collision model.

![Original generated top-down preview](pinnacle-4.0-preview.svg)

## Primary references

- [RECF Achieve Pinnacle v4.0](https://games.recf.org/achieve/4.0), dated December 27, 2026: sections 1.2, 1.5, 3, 5.2 and 7.3.
- [Official printable v4.0 game manual](https://games.recf.org/manuals/uploads/e2ee63e3-e52c-4c19-9a5e-ffd3e32fe9ed.pdf), especially pages 15–18 and 27–29.
- [Official field setting guide, Figure 3.0.2](https://games.recf.org/manuals/uploads/d94a93c4-bb90-4bee-9234-cd4ac32c91e2.png), source of the placement estimates. The original is linked, not redistributed.
- [RECF Q&A 11](https://games.recf.org/achieve/qa/11) on legal tile dimensions and variations; [Q&A 139](https://games.recf.org/achieve/qa/139) on potential distance-sensor issues with clear perimeters.
- [VEX Override v2.2, Appendix A](https://manuals.vex.com/v5/override/v2.2/appendix-a/), *only* the dimensioned drawing of the approved VEX Portable Competition Field Perimeter (276-8242), not any of the Override scoring elements or field layout.

No official dimensioned Pinnacle fixture drawings or CAD assembly were located in the linked resources. The field package distinguishes nominal hardware specifications and manual-provided rough dimensions from visually inferred positions and simplified envelopes.

## Coordinate convention

Coordinates are inches, centered at the inside perimeter midpoint. Positive X is to the right; positive Y is up. Robot headings and object rotations increase clockwise from +Y. A rectangle's width is its local X dimension, and length lies along local Y.

In the exported package, red starts at the bottom, blue at the top, Neutral 1 is on the left, and Neutral 2 is on the right. This is a 90° counterclockwise rotation of the official top-down figure. Convert a point from manual-figure axes by `(x, y) → (-y, x)`; a compass angle by `(h − 90) mod 360`.

Pinnacle is nominally 12 by 12 feet. This package uses the portable VEX perimeter's published inner wall spacing (140.40 inches on each axis, bounds ±70.20 inches). Its visual tile grid is six by six with 23.4-inch effective pitch. Other legal perimeters may differ. The portable perimeter drawing specifies 11.54-inch wall height from its base; the simulator uses its standard perimeter/range abstraction.

## Geometry provenance

| Feature | Basis | Simulation treatment |
|---|---|---|
| Field perimeter | Published portable-perimeter inside spacing | Automatically generated closed boundary; verify your actual perimeter |
| 7 fixed goals | Grid junction centers from v4.0 figure; approximate manual heights 3.25 in (alliance), 5.77 in (neutral), 8.77 in (center); approximate 6-in square footprint | Conservative rectangular solid and sensor-visible |
| 4 loaders | Revised v4.0 location midway along adjoining side rows, down position; approximate 4 × 4.5-in inside footprint and 11-in height | **Decorative** frame; the separately modeled loaded practice object provides the contact and sensor surface, not the entire rectangle |
| 4 loaded practice targets | Centered pin plus cup at each loader; 3.16-in diameter cup, approximately 9.98-in combined height assuming 3.5-in protruding pin above its 6.48-in cup (not measured) | Fixed union envelope with explicit centered 3.16 × 3.16-in local hitbox; a replenishable training stand-in, not part of the official unloaded match starting layout |
| 4 wall rollers | Revised locations and initial yellow faces from figure; estimated 26 × 1.5-in inboard envelopes at 8.5–13-in elevation | Fixed solid and sensor-visible approximation; no roller rotation |
| 27 starting pins | Manual size approx. 6.5 × 3.02 in; figure-scaled positions, orientation and visible color | 16 lying loose pins use movable solid bodies and height-gated sensor returns. Seven on goals and four standing in corner groups are display-only |
| 16 separately visible cups | Manual size approx. 6.48 × 3.16 in; figure positions | 4 isolated cups are movable and sensor-visible; 12 corner-group cups are display-only. Four robot-carried preload cups are not added to the floor |
| Tape and tile seams | Figure grid; estimated one-inch tape | Non-solid, sensor-invisible |

The 27 on-field pins include four red/blue, eight red/yellow, eight blue/yellow and seven yellow/yellow. Seven stand on goals, four stand in corner cup groups and sixteen lie on their sides. Colors are schematic; nesting depths and exact shape profiles are not measured. Off-field supplies and robot preloads are deliberately omitted. The four added practice loader targets are **not** included in the 27 pin/16 visible cup count, which describes the separately modeled official field-piece layout. The model does not simulate grasping, stacking, scoring, cup tipping, loader articulation or changing roller faces. The 3-cup corner groups are kept together as illustrations: making overlapping elevated shapes independent floor bodies would cause phantom pushes. Sensor-visible pieces present a planar envelope over the authored Z interval, not a material-specific optical surface. Cup transparency, clear walls, changing objects and sensing height may all affect actual distance readings. Fixed sensor returns are simplified; no field landmark is independently measured by the simulator.

## Reading and authoring this model

Select **Pinnacle (bundled)** for the enhanced practice layout, or import a copy of the JSON file as a custom field to experiment. A project that already stores a copy of an older field keeps that original geometry and contact behavior. Compare layouts on a duplicate project rather than replacing a saved field during practice.

Take `pin-red-north-outer` as an example. Its center is (−50.05, −46.8) inches, its 270° heading points toward −X, and its conservative footprint is 3.02 × 6.5 inches. It occupies Z = 0–3.02 inches. `appearance.shape: "pin"` draws the piece; the red `accent_color` moves and rotates with its yellow body rather than being a separate obstacle. A low front-facing distance sensor can see this pin; one mounted above 3.02 inches should look over it. A return also depends on direction and occlusion.

**Try a push:** In a copy, keep that one pin, clear the other loose objects, and set a rectangular practice chassis a few inches clear of its west end. Face +X (90°), move forward slowly and watch the field replay as the nose meets the pin. Reset and offset the start sideways to compare a glancing contact. As a control, repeat against an alliance goal: the chassis cannot push the anchored goal across the tile. This tests contact geometry, not scoring, and does not require hardware.

### Loader docking, collision and simulated readings

A loader is two separately identified elements, not a single solid block:

- `loader-red-north` (and its three siblings) models the visible frame, centered at (−35.1, −68.2) in. Its 4.5 × 4.0-in decorative envelope points inward (+local Y), with `solid: false` and `sensor_visible: false` to avoid falsely obstructing the approach or giving a distance return from the frame's completely filled proxy rectangle.
- `loader-red-north-practice-target` represents a pin nested in a cup already available at the center. This separate element has `solid: true`, `sensor_visible: true` and one local hitbox, centered at (0,0), width and length 3.16 in, rotation 0 relative to the parent. Its approximate height interval is 0–9.98 in. This is a single combined bounding rectangle: an actual upper pin is narrower than the cup, and the loader rails may still obstruct some hardware or sensor angles. Neither static target nor artwork simulates grasp, replenishment timing or contact between actual frame hardware and claw.

For a virtual example with a 16 × 16-in practice chassis, front sensor 8 inches ahead of its center, z = 3 in, facing −Y at 180°, the red loader target first intercepts the centered sensor at Y = −66.62 in. At chassis pose (−35.1, −55, 180°) the front sensor is at Y = −63, so the gap is 3.62 in (91.95 mm). A slow forward move toward the loader can cross a 70 mm comparison threshold while staying clear of the modeled face. If you start too close to the target or set the sensor's blind range too high, a simulated reading may not detect it. Use the true sensor and mount values; do not tune offsets just to force a reading. For an **empty** practice loader, remove only its `-practice-target` element; keep frame artwork and any independently measured frame collision geometry you require. The perimeter remains a possible return. This exercise verifies model behavior, not physical collection or scoring.

[RECF manual v4.0, rule 3.3.4](https://games.recf.org/achieve/4.0) states team loading takes place during play rather than before the match. The repeatedly available practice target is deliberately an exercise fixture, not an official starting object or a simulated referee/loader operator. Remove it when modeling an unloaded starting layout. No pin/cup is carried away by any simulated pneumatic output.

**What to change in your own copy:**

| Field input | Effect | Supplied baseline |
|---|---|---|
| `x`, `y`, `rotation` | Where the element starts and which direction its local +Y end points | Field-guide placements |
| `width`, `length` | Oriented bounds for artwork and the ordinary collision rectangle; explicit local `hitboxes` may replace that rectangle for fixed elements | Rough outside dimensions; frames have decorative envelopes |
| `z_min`, `z_max`, `sensor_visible` | Whether a range beam at a given elevation can return from the body | Lying pins 0–3.02 in; upright cups 0–6.48 in |
| `physics.body` and `solid` | Only solid `dynamic` pieces move on contact; fixed goals, practice targets and rollers don't need a physics block | 20 dynamic pieces, 15 fixed contact envelopes and four decorative loader frames |
| `hitboxes` | Optional list of parent-local oriented rectangles replacing a fixed element's contact/range footprint, using its flags and elevation | One centered 3.16 × 3.16-in hitbox per practice loader target |
| `physics.mass_lb` | Mass in pounds, not ounces or kilograms | Pin 0.22 lb; cup 0.18 lb |
| `physics.friction`, `physics.restitution` | Dimensionless floor drag and rebound parameters (0–1) | Pin 0.34 / 0.05; cup 0.39 / 0.03 |

The last two rows are **illustrative starting parameters, not measured RECF specifications**. Weigh a sample object; measure slide distance from a consistent approach on your own tiles and fit friction. Compare rebound separately against a fixed fixture. Repeat across several headings before relying on a narrow clearance. A rectangular body approximation cannot independently predict rolling or tipping of a real pin.

## Calibration

1. Copy the package and measure the inside dimensions of your actual perimeter. Compare its center to the odometry origin.
2. Record fixture centers, their actual plan footprints, top and bottom elevations, and their sensor reflectivity at the intended distance-sensor height. If using a robot chassis model, confirm its clearance envelope.
3. Update the bounding elements and markings in your copy, preserving each object's stable identifier where possible. Verify all orientations and object placement against Figure 3.0.2.
4. Validate, pack and preview with the SDK before importing; view the whole field in SIM.
5. Keep `approximation` true until geometry relevant to collision and ranging has been verified. Document the measurement date and method in source and metadata. The current manual allows ±1 inch component and starting-object variation, in addition to any measurement uncertainty.
6. Validate actual clearances, wall readings and repeatability independently using supervised, low-speed practice. Onboard estimates and this reference geometry are not external ground truth.

```sh
python3 aerofield.py validate fields/pinnacle-4.0.aerofield.json
python3 aerofield.py preview fields/pinnacle-4.0.aerofield.json preview.svg
python3 aerofield.py pack measured.json measured.aerofield.json
```

The preview is generated locally from the package, without any embedded RECF image, photography, external fonts or network requests.
