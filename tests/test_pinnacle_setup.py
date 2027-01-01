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
                              ["goal"]*7 + ["roller"]*4 + ["loader-target"]*4)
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


    def test_loader_appearance_does_not_replace_loaded_target_geometry(self):
        frames = [e for e in self.objects if e["kind"] == "loader"]
        targets = {e["id"]: e for e in self.objects if e["kind"] == "loader-target"}
        self.assertEqual(len(frames), 4)
        self.assertEqual(len(targets), 4)
        for frame in frames:
            t = targets[frame["id"]+"-practice-target"]
            with self.subTest(loader=frame["id"]):
                self.assertFalse(frame["solid"])
                self.assertFalse(frame["sensor_visible"])
                self.assertNotIn("hitboxes", frame)
                self.assertEqual((t["x"], t["y"], t["rotation"]),
                                 (frame["x"], frame["y"], frame["rotation"]))
                self.assertTrue(t["solid"] and t["sensor_visible"])
                self.assertNotEqual(t.get("physics", {}).get("body"), "dynamic")
                self.assertEqual(t["hitboxes"], [{"x": 0, "y": 0, "width": 3.16,
                                                  "length": 3.16, "rotation": 0}])
                child = aerofield.world_hitbox(t, t["hitboxes"][0])
                # Child and artwork have independent meanings; target is smaller than
                # its open frame in both dimensions, without crossing its bounding edge.
                self.assertLess(child["width"], frame["width"])
                self.assertLess(child["length"], frame["length"])
                self.assertEqual((t["z_min"], t["z_max"]), (0, 9.98))
        t = targets["loader-red-north-practice-target"]
        child = aerofield.world_hitbox(t, t["hitboxes"][0])
        face = max(y for x, y in aerofield.corners(child))
        gap_in = (-55 - 8) - face
        self.assertAlmostEqual(face, -66.62)
        self.assertAlmostEqual(gap_in, 3.62)
        self.assertGreater(gap_in * 25.4, 70.0)  # approach before reading triggers
        self.assertGreater(gap_in - 1.0, 1.0)  # after 1 in travel, not in a 1 in blind range
        self.assertLess((gap_in - 1.0) * 25.4, 70.0)
