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
| 4 loaders | Revised v4.0 location midway along adjoining side rows, down position; approximate 4 × 4.5-in inside footprint and 11-in height | Fixed conservative solid and sensor-visible |
| 4 wall rollers | Revised locations and initial yellow faces from figure; estimated 26 × 1.5-in inboard envelopes at 8.5–13-in elevation | Fixed solid and sensor-visible approximation; no roller rotation |
| 27 starting pins | Manual size approx. 6.5 × 3.02 in; figure-scaled positions, orientation and visible color | Visual-only game pieces; secondary color overlays are not extra pins |
| 16 separately visible cups | Manual size approx. 6.48 × 3.16 in; figure positions | Visual-only; four robot-carried preload cups reconcile the manual count of 20 on-field |
| Tape and tile seams | Figure grid; estimated one-inch tape | Non-solid, sensor-invisible |

The 27 on-field pins include four red/blue, eight red/yellow, eight blue/yellow and seven yellow/yellow. Seven stand on goals, four stand in corner cup groups and sixteen lie on their sides. Colors are schematic; nesting depths and exact shape profiles are not measured. Other supplies and robot preloads are deliberately omitted. The model does not simulate grasping, stacking, scoring, movable-element range returns, loader articulation or changing roller faces. Cup transparency, clear walls, changing objects and sensing height may all affect actual distance readings. Fixed sensor returns are simplified; no field landmark is independently measured by the simulator.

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
