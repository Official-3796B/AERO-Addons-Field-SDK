"""v1 extended fields: local artwork, strict PNG structure, child boxes and CLI."""
import base64
import copy
import json
import subprocess
import struct
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
import zlib
from pathlib import Path
import aerofield as sdk

ROOT=Path(__file__).resolve().parents[1]
EXAMPLE=ROOT/"examples/cad-traced.aerofield.json"
BG=ROOT/"examples/cad-grid.png"


def chunk(kind,payload):
    return struct.pack(">I",len(payload))+kind+payload+struct.pack(">I",zlib.crc32(kind+payload))


def make_png(w,h,extra=b"",split=False):
    # Solid black grayscale rows, compress without allocating a huge raster.
    z=zlib.compressobj()
    data=b"".join(z.compress(b"\0"*(w+1)) for _ in range(h))+z.flush()
    idat=chunk(b"IDAT",data)
    if split:
        idat=chunk(b"IDAT",data[:10])+chunk(b"sRGB",b"\0")+chunk(b"IDAT",data[10:])
    return sdk.PNG_SIGNATURE+chunk(b"IHDR",struct.pack(">IIBBBBB",w,h,8,0,0,0,0))+extra+idat+chunk(b"IEND",b"")


def art(raw):
    return {"png_base64":base64.b64encode(raw).decode("ascii")}


class CADTest(unittest.TestCase):
    def setUp(self):
        self.field=sdk.load(EXAMPLE)
        self.obj=self.field["elements"][0]

    def reject(self,mut):
        f=copy.deepcopy(self.field)
        mut(f)
        with self.assertRaises(sdk.FieldError):
            sdk.validate(f)

    def test_fixture_exact_preview(self):
        self.assertEqual(sdk.pack(self.field),EXAMPLE.read_bytes())
        svg=sdk.preview(self.field)
        self.assertEqual(svg,(ROOT/"examples/cad-traced.svg").read_text())
        self.assertEqual(len(ET.fromstring(svg).findall(".//{http://www.w3.org/2000/svg}image")),2)
        self.assertNotIn("javascript:",svg)
        self.assertEqual(len(self.obj["hitboxes"]),3)

    def test_child_transform_and_containment(self):
        b=dict(self.obj,x=10,y=20,rotation=90)
        child={"x":-2,"y":3,"width":2,"length":4,"rotation":30}
        world=sdk.world_hitbox(b,child)
        self.assertAlmostEqual(world["x"],13)
        self.assertAlmostEqual(world["y"],22)
        self.assertEqual(world["rotation"],120)
        for q in ([],[{"x":0,"y":0,"width":23,"length":20,"rotation":45}],
                  [dict(child,width=True)],[dict(child,rotation=361)],
                  [dict(child,x=12)],[dict(child,length=0)],[dict(child,extra=0)],
                  [child]*17):
            self.reject(lambda f:f["elements"][0].update(hitboxes=q))
        self.reject(lambda f:f["elements"][0].update(physics={"body":"dynamic","mass_lb":.5,"friction":.4,"restitution":0}))
        self.reject(lambda f:f["elements"][0].update(solid=False,sensor_visible=False))
        self.obj.update(solid=False,sensor_visible=True)
        sdk.validate(self.field)

    def test_total_active_box_cap(self):
        self.obj.pop("artwork")
        self.obj["hitboxes"]=[dict(self.obj["hitboxes"][0])]*16
        self.field["elements"]=[dict(self.obj,id="g"+str(i)) for i in range(32)]
        sdk.validate(self.field)
        extra=dict(self.obj,id="extra");del extra["hitboxes"]
        self.field["elements"].append(extra)
        with self.assertRaises(sdk.FieldError):
            sdk.validate(self.field)

    def test_invalid_art_encoding_and_png(self):
        raw=BG.read_bytes()
        bad_crc=bytearray(raw);bad_crc[29]^=1
        for record in ({},{"png_base64":"https://invalid.example/a.png"},
                       {"png_base64":self.field["artwork"]["png_base64"]+"\n"},
                       dict(art(raw),opacity=True),dict(art(raw),opacity=1.1),
                       dict(art(raw),url="no"),
                       art(raw[:25]),art(raw+b"trailing"),art(bytes(bad_crc)),
                       art(make_png(2049,1)),art(make_png(2,2,chunk(b"tEXt",b"k\0x"))),
                       art(make_png(2,2,chunk(b"iCCP",b"profile\0\0zip"))),
                       art(make_png(2,2,chunk(b"acTL",b"\0"*8))),
                       art(make_png(2,2,chunk(b"gAMA",b"\0"*5))),
                       art(make_png(2,2,split=True))):
            self.reject(lambda f:f.update(artwork=record))

    def test_aggregate_assets_and_pixels(self):
        small=art(make_png(1,1))
        base=copy.deepcopy(self.obj);base.pop("hitboxes");base["artwork"]=small
        f=copy.deepcopy(self.field);f.pop("artwork")
        f["elements"]=[dict(base,id="g"+str(i)) for i in range(32)]
        sdk.validate(f)
        f["elements"].append(dict(base,id="extra"))
        with self.assertRaises(sdk.FieldError):sdk.validate(f)
        wide=art(make_png(2048,2048))
        f["elements"]=[dict(base,id="g"+str(i),artwork=wide) for i in range(4)]
        sdk.validate(f)
        f["artwork"]=wide
        with self.assertRaises(sdk.FieldError):sdk.validate(f)

    def test_cli_embeds_field_and_exact_object(self):
        def run(*args):
            return subprocess.run([sys.executable,str(ROOT/"aerofield.py"),*map(str,args)],capture_output=True,timeout=5)
        with tempfile.TemporaryDirectory() as tmp:
            a=Path(tmp)/"a.aerofield.json"; b=Path(tmp)/"b.aerofield.json"
            self.assertEqual(run("embed-png",EXAMPLE,BG,a,"--opacity","0.7").returncode,0)
            self.assertEqual(sdk.load(a)["artwork"]["opacity"],.7)
            self.assertEqual(run("embed-png",a,ROOT/"examples/open-goal.png",b,"--element","open-goal").returncode,0)
            self.assertIn("artwork",sdk.load(b)["elements"][0])
            self.assertNotEqual(run("embed-png",a,BG,b,"--element","OPEN-GOAL","--force").returncode,0)
            self.assertNotEqual(run("embed-png",a,BG,b).returncode,0)


if __name__=="__main__":
    unittest.main()
