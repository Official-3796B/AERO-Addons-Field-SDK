"""Physical starting-layout invariants of the bundled RECF practice field."""
import itertools
import math
from pathlib import Path
import unittest

import aerofield

ROOT = Path(__file__).resolve().parents[1]


def gap(a, b):
    """Largest separating-axis gap; negative means two box interiors overlap."""
    p, q = aerofield.corners(a), aerofield.corners(b)
    gaps = []
    for body in (a, b):
        angle = math.radians(body["rotation"])
        for dx, dy in ((math.cos(angle), -math.sin(angle)), (math.sin(angle), math.cos(angle))):
            px = [dx*x + dy*y for x, y in p]
            qx = [dx*x + dy*y for x, y in q]
            gaps.append(max(min(px)-max(qx), min(qx)-max(px)))
    return max(gaps)


class PinnacleSetup(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.field = aerofield.load(ROOT/"fields/pinnacle-4.0.aerofield.json")
        cls.objects = cls.field["elements"]
        cls.dynamic = [e for e in cls.objects if e.get("physics", {}).get("body") == "dynamic"]

    def test_counts_static_dynamic_and_drawing(self):
        self.assertTrue(self.field["approximation"])
        self.assertEqual((self.field["width"], self.field["height"]), (140.4, 140.4))
        self.assertCountEqual([e["kind"] for e in self.dynamic], ["pin"]*16 + ["cup"]*4)
        self.assertCountEqual([e["kind"] for e in self.objects if e["solid"] and e not in self.dynamic],
                              ["goal"]*7 + ["roller"]*4 + ["loader"]*4)
        self.assertTrue(all(e["solid"] and e["sensor_visible"] for e in self.dynamic))
        self.assertTrue(all(e["z_min"] == 0 for e in self.dynamic))
        self.assertFalse(any(e["kind"] == "pin-color" for e in self.objects))
        self.assertTrue(all("appearance" in e for e in self.objects if e["kind"] != "tape"))
        pin = next(e for e in self.objects if e["id"] == "pin-red-north-outer")
        self.assertEqual(pin["appearance"], {"shape": "pin", "accent_color": "#D44748"})

    def test_no_initial_body_penetration(self):
        solids = [e for e in self.objects if e["solid"]]
        for a, b in itertools.combinations(solids, 2):
            if a in self.dynamic or b in self.dynamic:
                with self.subTest(a=a["id"], b=b["id"]):
                    self.assertGreaterEqual(gap(a, b), -1e-6)
