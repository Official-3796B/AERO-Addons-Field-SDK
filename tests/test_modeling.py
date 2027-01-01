"""Extended v1: exercise data-only physical/visual descriptors and old geometry."""
import copy
import json
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

import aerofield as sdk

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples/push-lane.aerofield.json"


class Modeling(unittest.TestCase):
    def setUp(self):
        self.field = sdk.load(EXAMPLE)
        self.pin = self.field["elements"][1]

    def bad(self):
        with self.assertRaises(sdk.FieldError):
            sdk.validate(self.field)

    def test_example_and_old_package(self):
        self.assertEqual(sdk.pack(self.field), EXAMPLE.read_bytes())
        self.assertEqual(sdk.preview(self.field),
                         (ROOT / "examples/push-lane.svg").read_text())
        del self.pin["physics"]
        for e in self.field["elements"]:
            del e["appearance"]
        self.assertEqual(sdk.decode(sdk.pack(self.field)), self.field)

    def test_bounded_material_values(self):
        for key, choices in {"body": ("kinematic", [], 1), "mass_lb": (False, -2, 0, 10001, 1e308),
                             "friction": (True, -.01, 1.01, "0.3", float("nan")),
                             "restitution": (True, -.01, 1.01, float("inf"))}.items():
            for v in choices:
                with self.subTest(key=key, value=v):
                    old = self.pin["physics"][key]
                    self.pin["physics"][key] = v
                    self.bad()
                    self.pin["physics"][key] = old
        self.pin["physics"].update(mass_lb=10000, friction=0, restitution=1)
        sdk.validate(self.field)

    def test_moving_requires_solid_and_explicit_values(self):
        self.pin["solid"] = False
        self.bad()
        self.pin["physics"]["body"] = "static"
        sdk.validate(self.field)
        for k in tuple(self.pin["physics"]):
            v = self.pin["physics"].pop(k)
            self.bad()
            self.pin["physics"][k] = v
        self.pin["physics"]["mesh_uri"] = "no"
        self.bad()

    def test_dynamic_count_cap(self):
        for i in range(63):
            self.field["elements"].append(dict(self.pin, id="copy-%d" % i))
        sdk.validate(self.field)
        self.field["elements"].append(dict(self.pin, id="extra"))
        self.bad()

    def test_art_is_bounded_and_declarative(self):
        for a in (False, {}, {"shape":"cube"}, {"shape":[]},
                  {"shape":"cup","accent_color":"url(#remote)"},
                  {"shape":"roller","texture":"https://invalid.example"},
                  {"shape":"goal","accent_color":42}):
            self.pin["appearance"] = a
            self.bad()
        for shape in ("box","pin","cup","goal","roller"):
            self.pin["appearance"] = {"shape":shape}
            xml = ET.fromstring(sdk.preview(self.field))
            self.assertTrue(xml.findall("{http://www.w3.org/2000/svg}g"))
            self.assertNotIn("href=", ET.tostring(xml).decode())
        for invalid in ("physics", "appearance"):
            self.field["segments"] = [{"kind":"rail","x1":-1,"y1":0,"x2":1,
                                      "y2":0,"z_min":0,"z_max":2,
                                      "solid":True,"sensor_visible":True,
                                      invalid:copy.deepcopy(self.pin[invalid])}]
            self.bad()

    def test_cli_pack_roundtrip_and_invalid_nonzero(self):
        def run(*args):
            return subprocess.run([sys.executable, str(ROOT/"aerofield.py"), *map(str, args)],
                                  capture_output=True, timeout=10)
        with tempfile.TemporaryDirectory() as tmp:
            dst = Path(tmp)/"out.aerofield.json"
            self.assertEqual(run("pack",EXAMPLE,dst).returncode, 0)
            self.assertEqual(dst.read_bytes(), EXAMPLE.read_bytes())
            self.assertEqual(run("preview",dst,Path(tmp)/"out.svg").returncode, 0)
            self.pin["solid"] = False
            dst.write_text(json.dumps(self.field))
            res = run("validate",dst)
            self.assertNotEqual(res.returncode, 0)
            self.assertIn(b"dynamic element must be solid", res.stderr)
