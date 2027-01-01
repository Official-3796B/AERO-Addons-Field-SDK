# Model a push lane: one loose piece and one fixed rail

Build [this complete example](../examples/push-lane.aerofield.json) in an empty practice field. It uses illustrative measurements: a 3 × 3 inch pin with a 5 inch height and an anchored 22 × 4 inch rail. The field is 96 × 72 inches. Nothing here describes an official game's materials.

## Keep three decisions separate

1. **What you see.** Base color, accent and shape let the renderer distinguish a cup rim from a pin cap or a roller from a goal. A custom `kind` is a descriptive label; choose `appearance.shape` explicitly. The shape follows the element's pose, including rotation. No meshes, remote textures, executable materials or scripts are loaded.
2. **What can collide.** `width`, `length`, `rotation` and `solid` define a single oriented rectangle. A circular-looking cup still collides as that rectangle. `physics.body` decides whether a solid stays put or can move. To make a goal with an actual opening, use separate **fixed** rails around the opening, not a solid rectangle painted like a U. Conversely, use a *single* dynamic body per loose piece: adjacent dynamic records are not welded or parented. Do not overlay standalone decorative elements that should follow a moving body.
3. **What can reflect a distance reading.** Set `sensor_visible` and the actual bottom/top elevations in inches. These determine whether a ray at the sensor's mounting height may hit the footprint. Make tape both nonsolid and sensor-invisible. An overhead rail can be nonsolid and sensor-visible at its own elevation. A moving sensor-visible body is not a fixed wall landmark; do not assume a short range return should reset odometry.

## Measure and place

Use the *inside* field dimensions. Measure to each object's center, not its nearest edge. Subtract half the field dimensions if using a lower-left origin. Width is the local X extent; length is local Y. Headings rotate clockwise from field +Y, so 90° points toward +X. Lay out the rotated corners as a final check. Set `z_min` and `z_max` to heights above the playing surface, not heights above the chassis. Record the source, uncertainty and tile type. Set `approximation:true` while any important dimensions or material settings are estimated.

Here is the movable piece from the example; place it inside the top-level `elements` array:

```json
{
  "id":"orange-piece", "kind":"practice-object",
  "x":0, "y":0, "width":3, "length":3, "rotation":0,
  "z_min":0, "z_max":5, "solid":true, "sensor_visible":true,
  "color":"#E49A51", "appearance":{"shape":"pin","accent_color":"#FFDC9F"},
  "physics":{"body":"dynamic","mass_lb":0.5,"friction":0.35,"restitution":0.05}
}
```

Weigh a real piece on a scale; ounces ÷ 16 gives pounds. Do not include the robot's mass. Use the assembled object's mass, not the density of its plastic. The rail at (0,20) omits `physics`: it remains fixed because it explicitly sets `solid:true` and does not opt into a dynamic body. Adding a goal appearance does not turn on a scoring rule. A marking only needs its geometry and both flags set to false.

## Pack, inspect, import

From the SDK root:

```sh
python3 aerofield.py validate examples/push-lane.aerofield.json
python3 aerofield.py preview examples/push-lane.aerofield.json lane.svg
python3 aerofield.py pack examples/push-lane.aerofield.json practice-lane.aerofield.json
```

Inspect [the generated preview](../examples/push-lane.svg). The underlying polygon is the collision footprint; the smaller detail is artwork. Compare the rail's width against the field grid rather than trusting its apparent depth. The preview is a static starting view, **not** a physics test. In a SIM build supporting the extended schema, select **Import field** and open the packed JSON; use identical rig, code, start and settings across runs. A strict older SIM may reject `physics`/`appearance`; keep the original package and use a compatible build. Do not drop a descriptor silently to make a test pass.

## Test on the field

| Trial | What to do | What to look for |
|---|---|---|
| Baseline | Put a rectangular practice robot below the pin facing +Y, with enough room for half its length. Start stopped. | Pin starts at (0,0); rail remains at (0,20). Robot and pin should not overlap at reset. |
| Centered push | Drive slowly toward the center of the pin, then stop short of the rail. | Movable pin displaces; rail does not. Compare center displacement and stopping distance, not just rendered color. |
| Offset push | Reset, shift the start sideways by a fraction of the pin width, repeat. | Inspect yaw and sideways displacement. Repeated identical starts should give the same result. |
| Wall pinch | Push the pin against the rail at low speed. Repeat from the other side. | The pin should not pass through the rail or leave the boundary. The robot should not reach a target through an obstruction. |
| Two heights | Use one forward range sensor at 2 inches and another above 5 inches. Reset and repeat. | In a clear line of sight the low ray can hit the moving pin; the high ray should miss the pin, and may hit the rail or perimeter instead. |
| Compare controls | Repeat with just the pin's body changed to static; then try a different accent color with physics unchanged. | The static pin stays put. Art alone must not change contacts, readings or the recorded path. |

**Tune one coefficient at a time.** On the corresponding real practice surface, record start speed and distance traveled after release. Repeat several times rather than calibrating against one unusually long slide. Hold mass, start speed and body dimensions fixed; increase friction if the simulated object glides too far. For restitution, compare a low-speed straight impact with a fixed rail; measure speeds immediately before/after separating. The ratio of the **normal components** gives an empirical rebound estimate, not a guarantee of identical simulation behavior. Reduce restitution if the piece rebounds too far. Check a second speed and an off-center case before calling settings representative. Save the measurement method and spread in your source notes.

**Limits:** This is a top-down approximation. Height gates distance rays; it does not create vertical dynamics. Pins cannot tip or stack from these settings, and a colored goal does not confirm a score. This package does not emulate a clamp. Slipping, surface deformation, roller drives and complex assemblies may need a separate model. If a run does not match a real observation, first audit units, footprint, initial pose, sensor height and geometry before tuning coefficients. See [the complete field reference](reference.md) for field bounds and limits.
