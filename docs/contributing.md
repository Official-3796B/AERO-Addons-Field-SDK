# Testing and contributing fields

The Field SDK is separate from the simulator source and the encrypted AERO Addons Depot. Contributors can build and share data-only field packages without accessing private application source or team credentials. A field definition is not an AERO robot motion plugin.

## Submission checklist

1. Verify interior width/height, coordinates and units (inches).
2. Document source/provenance, measurement date and approximate geometry. Do not imply official endorsement.
3. Give distinct IDs to the objects, check rotations/dimensions and appropriate z-ranges.
4. Distinguish a decorative marker from a fixed obstruction and a pushable piece. For a movable piece, record its mass, material assumptions, height and actual footprint. Run the [straight, offset and wall-pinch checks](modeling.md#test-on-the-field) and note whether evidence is simulated or measured.
5. Never duplicate the automatic field perimeter or insert foreign code/assets/URLs to fetch.
6. Run the SDK validator, unit tests, and generate the preview.
7. Import into a current AERO Addons SIM build when available. Test multiple starting positions, both directions and sensors at known mounting heights. Check that visuals and distance/collision geometry align.
8. Share the authored JSON and final `.aerofield.json` package plus a preview and a concise explanation of changes and known limitations. If offered to the team's catalog, wait for a maintainer to verify data/redistribution rights and compatibility.

```sh
python3 -m unittest discover -s tests -v
python3 aerofield.py validate layout.json
python3 aerofield.py pack layout.json layout.aerofield.json
python3 aerofield.py preview layout.aerofield.json layout.svg
```

Compare the packed file with itself on a second run to confirm deterministic output. Verify that bad schema versions, invalid coordinates and unsafe attributes fail validation rather than being silently discarded.

Do not include passwords, private Depot manifests, private SIM source, proprietary assets, user data, binary code, scripts or robot telemetry in field submissions. The maintainer can decide whether a compliant contribution belongs in a field distribution. Existing licenses for any referenced designs must be respected; this SDK's example is original synthetic geometry.

## Making a format/tool change

Keep new schema properties backwards compatible with applications until a new explicit schema version has been supported. Coordinate a validator change with the simulator's importer; the desktop clients should not silently ignore unknown properties that could affect collision or sensor results.

Test standard dimensions, non-square fields, rotation, open structures, z-ranges and compound hitboxes. In particular, check that a traced opening is actually traversable/sensor-visible, and that removing artwork never affects physics. See [CAD tracing tests](cad-authoring.md#4-compare-visuals-against-actual-simulation). For reject-path tests include malformed UTF-8/JSON, duplicate keys, NaN/infinity, invalid numeric types, out-of-bounds rotated corners/segments, duplicate IDs, duplicate perimeter segments, and field complexity limits. Keep test packages synthetic; no production credentials are needed.

API tools should remain safe even for untrusted JSON input: bounded and declarative, no execution, archive extraction, remote asset loading or path references inside packages.
