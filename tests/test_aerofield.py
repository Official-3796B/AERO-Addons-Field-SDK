"""Synthetic and optional measured-layout tests; no real credentials or simulator."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET

import aerofield as sdk

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "examples/training-field.json"
PACKAGE = ROOT / "examples/training-field.aerofield.json"
PREVIEW = ROOT / "examples/training-field.svg"


class SDKTest(unittest.TestCase):
    def setUp(self):
        self.field = sdk.load(SOURCE)

    def reject(self, mutator):
        f = copy.deepcopy(self.field)
        mutator(f)
        with self.assertRaises(sdk.FieldError):
            sdk.validate(f)

    def test_example_roundtrip_and_preview(self):
        data = sdk.pack(self.field)
        self.assertEqual(sdk.decode(data), self.field)
        self.assertEqual(data, sdk.pack(sdk.decode(data)))
        self.assertEqual(data, PACKAGE.read_bytes())
        self.assertEqual(sdk.preview(self.field), PREVIEW.read_text(encoding="utf-8"))
        xml = ET.fromstring(sdk.preview(self.field))
        self.assertEqual(xml.tag, "{http://www.w3.org/2000/svg}svg")
        reverse = dict(reversed(list(self.field.items())))
        self.assertEqual(sdk.pack(reverse), data)

    def test_rotated_corners(self):
        b = dict(self.field["elements"][0], x=0, y=0, width=4,
                 length=10, rotation=90)
        corners = sdk.corners(b)
        self.assertAlmostEqual(min(x for x, _ in corners), -5)
        self.assertAlmostEqual(max(x for x, _ in corners), +5)
        self.assertAlmostEqual(min(y for _, y in corners), -2)
        self.assertAlmostEqual(max(y for _, y in corners), +2)
        # Local positive Y maps to field positive X at +90 degrees.
        self.assertAlmostEqual(corners[1][0], +5)

    def test_non_square_field(self):
        f = copy.deepcopy(self.field)
        f.update(width=150, height=80)
        self.assertEqual(sdk.validate(f), f)

    def test_nonnegative_height_and_order(self):
        for upd in [{"z_min":-1}, {"z_max":145}, {"z_min":15,"z_max":4}]:
            self.reject(lambda f: f["elements"][0].update(upd))
        self.reject(lambda f: f["segments"][0].update(z_min=100,z_max=10))

    def test_reject_bools_number_nan_and_schema(self):
        for k,v in [("width",True),("height",float("nan")),("width",float("inf")),
                    ("schema_version",2),("schema_version",True),("approximation",1),
                    ("width",0),("height",1),("width",1e45)]:
            self.reject(lambda f: f.update({k:v}))
        for k,v in [("width",0),("length",-1),("rotation",361),("x","6"),("solid",0),
                    ("sensor_visible",1),("id","bad/path"),("color","javascript")]:
            self.reject(lambda f: f["elements"][0].update({k:v}))

    def test_rotated_footprint_bounds(self):
        self.reject(lambda f:f["elements"][0].update(x=46,y=0,width=12,length=20,rotation=45))
        self.reject(lambda f:f["elements"][0].update(x=100))
        self.reject(lambda f:f["segments"][0].update(x2=49))
        self.reject(lambda f:f["segments"][0].update(x2=-32,y2=-10))
        self.reject(lambda f:f["segments"][0].update(x1=-48,x2=-48,y1=-9,y2=9))
        g=copy.deepcopy(self.field)
        g["segments"][0].update(x1=-48,y1=-10)
        self.assertEqual(sdk.validate(g),g)

    def test_unknown_executable_metadata_and_duplicates(self):
        self.reject(lambda f:f.update({"url":"https://invalid.example/test"}))
        self.reject(lambda f:f["elements"][0].update(script="run()"))
        self.reject(lambda f:f["elements"].append(copy.deepcopy(f["elements"][0])))
        self.reject(lambda f:f["elements"][1].update(id=f["elements"][0]["id"].upper()))
        self.reject(lambda f:f["segments"].append(dict(f["segments"][0],x1=-8,x2=-32)))
        self.reject(lambda f:f.update(metadata={"nested":{"data":"bad"}}))
        self.reject(lambda f:f.update(metadata={"note":"\u001b[1m"}))

    def test_markings_and_raised_support_independent_flags(self):
        b=self.field["elements"][2]; s=self.field["segments"][0]
        self.assertEqual(b["z_min"],b["z_max"])
        self.assertFalse(b["solid"]);self.assertFalse(b["sensor_visible"])
        self.assertFalse(s["solid"]);self.assertTrue(s["sensor_visible"])
        self.assertEqual(sdk.validate(self.field),self.field)

    def test_byte_and_complexity_limits(self):
        for data in [b"{}",b"\xff",b"{",b"null",b" "* (sdk.MAX_BYTES+1),
                     b'{"dupe":1,"dupe":2}',b'{"schema_version":NaN}',
                     b'{"schema_version":Infinity}', b"["*10000+b"]"*10000]:
            with self.assertRaises(sdk.FieldError):
                sdk.decode(data)
        self.reject(lambda f:f.update(elements=f["elements"]*200))
        self.reject(lambda f:f.update(segments=f["segments"]*1025))

    def test_static_svg_escapes_text(self):
        f=copy.deepcopy(self.field)
        f["name"]='<script>alert("no")</script>'
        svg=sdk.preview(f)
        root=ET.fromstring(svg)
        self.assertFalse(root.findall(".//{http://www.w3.org/2000/svg}script"))
        self.assertIn("&lt;script&gt;",svg)
        self.assertNotIn("javascript:",svg)
        self.assertNotIn("xlink:href",svg)

    def test_cli(self):
        def cli(*args):
            return subprocess.run([sys.executable,str(ROOT/"aerofield.py"), *map(str,args)],
                                  capture_output=True, text=True, timeout=5)
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"field.aerofield.json"; svg=Path(tmp)/"preview.svg"
            self.assertEqual(cli("validate",SOURCE).returncode,0)
            self.assertEqual(cli("pack",SOURCE,p).returncode,0)
            self.assertEqual(p.read_bytes(),sdk.pack(self.field))
            self.assertNotEqual(cli("pack",SOURCE,p).returncode,0)
            self.assertEqual(cli("pack",SOURCE,p,"--force").returncode,0)
            self.assertEqual(cli("preview",p,svg).returncode,0)
            self.assertIn("<svg",svg.read_text(encoding="utf-8"))
            self.assertNotEqual(cli("pack",SOURCE,Path(tmp)/"out.exe").returncode,0)
            p.write_text("{}",encoding="utf-8")
            self.assertNotEqual(cli("validate",p).returncode,0)

    def test_field_schema_shape_consistent(self):
        s=json.loads((ROOT/"schema/aerofield-v1.schema.json").read_text(encoding="utf-8"))
        self.assertEqual(set(s["required"]),sdk.ROOT)
        self.assertEqual(set(s["$defs"]["element"]["required"]),sdk.BOX)
        self.assertEqual(set(s["$defs"]["segment"]["required"]),sdk.SEGMENT)
        self.assertEqual(s["properties"]["schema_version"]["const"],1)
        self.assertFalse(s["additionalProperties"])

    def test_distributable_fields(self):
        packages=list((ROOT/"fields").glob("*.aerofield.json"))
        for path in packages:
            with self.subTest(path=path.name):
                f=sdk.load(path)
                self.assertEqual(sdk.decode(sdk.pack(f)),f)
                ET.fromstring(sdk.preview(f))


if __name__=="__main__":
    unittest.main()
