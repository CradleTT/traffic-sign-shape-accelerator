"""Unit test cho trich xuat feature Stage 2 (tinh tay). Chay: python -m unittest discover golden_model"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage2_golden as g2  # noqa: E402


def stream_from_points(points, w=16, h=16):
    s = set(points)
    return [(x, y, 1 if (x, y) in s else 0) for y in range(h) for x in range(w)]


class TestExtract(unittest.TestCase):
    def setUp(self):
        # Vien hinh vuong 4..11 x 4..11 (canh dung 1 pixel)
        pts = [(x, 4) for x in range(4, 12)] + [(x, 11) for x in range(4, 12)]
        pts += [(4, y) for y in range(5, 11)] + [(11, y) for y in range(5, 11)]
        self.f = g2.extract_features(stream_from_points(pts), 16, 16)

    def test_extent(self):
        f = self.f
        self.assertEqual((f["xmin"], f["xmax"], f["ymin"], f["ymax"]), (4, 11, 4, 11))
        self.assertEqual(f["n"], 28)

    def test_projections(self):
        self.assertEqual(self.f["ph"][4], 8)
        self.assertEqual(self.f["ph"][7], 2)
        self.assertEqual(self.f["pv"][4], 8)
        self.assertEqual(self.f["pv"][6], 2)
        self.assertEqual(sum(self.f["ph"]), 28)

    def test_row_col_extent(self):
        f = self.f
        self.assertEqual((f["rl"][7], f["rr"][7]), (4, 11))
        self.assertEqual((f["ct"][6], f["cb"][6]), (4, 11))
        self.assertIsNone(f["rl"][2])
        self.assertEqual(g2.row_width(f, 7), 8)
        self.assertEqual(g2.col_height(f, 6), 8)

    def test_profiles_square(self):
        p = g2.profiles(self.f)
        self.assertEqual((p["w"], p["h"]), (8, 8))
        self.assertEqual(p["row_y"], [5, 6, 7, 8, 9, 10, 11])   # 4 + (8k >> 3)
        self.assertTrue(all(v == 8 for v in p["row_w"]))

    def test_frac_index_shift_add(self):
        for size in range(1, 130):
            for k in range(0, 9):
                self.assertEqual(g2.frac_index(0, size, k), (size * k) >> 3)

    def test_empty(self):
        f = g2.extract_features(stream_from_points([]), 16, 16)
        self.assertIsNone(g2.profiles(f))


if __name__ == "__main__":
    unittest.main()
