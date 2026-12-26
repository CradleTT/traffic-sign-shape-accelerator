"""Unit test cho golden model Stage 1 (tinh tay). Chay: python -m unittest discover golden_model"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage1_golden as g1  # noqa: E402


def const_img(v, w=8, h=8):
    return [[v] * w for _ in range(h)]


class TestGaussianCross(unittest.TestCase):
    def test_max_value(self):
        # 4*15 + 4*15 = 120, 120 >> 3 = 15
        self.assertEqual(g1.gaussian_cross_px(15, 15, 15, 15, 15), 15)

    def test_rounding(self):
        # Lam tron (s + 4) >> 3
        self.assertEqual(g1.gaussian_cross_px(0, 0, 1, 0, 0), 1)    # 4 -> 8 >> 3 = 1
        self.assertEqual(g1.gaussian_cross_px(0, 0, 0, 1, 1), 0)    # 2 -> 6 >> 3 = 0
        self.assertEqual(g1.gaussian_cross_px(1, 1, 3, 1, 1), 2)    # 16 -> 20 >> 3 = 2
        self.assertEqual(g1.gaussian_cross_px(2, 3, 5, 4, 6), 4)    # 35 -> 39 >> 3 = 4
        self.assertEqual(g1.gaussian_cross_px(2, 3, 5, 5, 6), 5)    # 36 -> 40 >> 3 = 5

    def test_truncation(self):
        # Cat cut s >> 3 (chi de so sanh)
        self.assertEqual(g1.gaussian_cross_px(0, 0, 1, 0, 0, rnd=False), 0)
        self.assertEqual(g1.gaussian_cross_px(2, 3, 5, 5, 6, rnd=False), 4)

    def test_valid_region(self):
        g = g1.gaussian_cross(const_img(7))
        self.assertIsNone(g[0][3])
        self.assertIsNone(g[3][7])
        self.assertEqual(g[1][1], 7)
        self.assertEqual(g[6][6], 7)


class TestGradientCross(unittest.TestCase):
    def test_values(self):
        self.assertEqual(g1.gradient_cross_px(0, 0, 0, 0), 0)
        self.assertEqual(g1.gradient_cross_px(0, 0, 15, 15), 30)   # max 5-bit
        self.assertEqual(g1.gradient_cross_px(9, 2, 5, 4), 3 + 5)  # |5-2| + |4-9|

    def test_flat_image_no_edge(self):
        _, d, e = g1.run_stage1(const_img(9), t=1)
        self.assertTrue(all(v == 0 for _, _, v in g1.valid_stream(d)))
        self.assertTrue(all(v == 0 for _, _, v in g1.valid_stream(e)))

    def test_region_none_is_124(self):
        d = g1.gradient_cross(g1.gaussian_cross(const_img(0, 128, 128)), "none")
        vs = g1.valid_stream(d)
        self.assertEqual(len(vs), 124 * 124)
        self.assertEqual((vs[0][0], vs[0][1]), (2, 2))
        self.assertEqual((vs[-1][0], vs[-1][1]), (125, 125))

    def test_region_padded_is_126(self):
        for mode in ("zero", "replicate"):
            d = g1.gradient_cross(g1.gaussian_cross(const_img(0, 128, 128)), mode)
            vs = g1.valid_stream(d)
            self.assertEqual(len(vs), 126 * 126)
            self.assertEqual((vs[0][0], vs[0][1]), (1, 1))

    def test_vertical_step_edge(self):
        # Trai = 0, phai = 15: canh doc o giua anh 8x8
        img = [[0] * 4 + [15] * 4 for _ in range(8)]
        _, d, e = g1.run_stage1(img, t=4)
        # Hang giua, cot 2..5 (vung hop le none)
        # G: x=2 -> 0, x=3 -> (0*4+0+0+15+0)/8 = 15>>3 = 1, x=4 -> (60+0+15+15+15)=105>>3 = 13, x=5 -> 15
        g = g1.gaussian_cross(img)
        # G (lam tron): x=3 -> (15+4)>>3 = 2, x=4 -> (105+4)>>3 = 13
        self.assertEqual([g[4][x] for x in range(1, 7)], [0, 0, 2, 13, 15, 15])
        # D(x) = |G(x+1) - G(x-1)| (tren duoi bang nhau)
        self.assertEqual([d[4][x] for x in range(2, 6)], [2, 13, 13, 2])
        self.assertEqual([e[4][x] for x in range(2, 6)], [0, 1, 1, 0])

    def test_threshold_cmp(self):
        d = [[None, 3, 4, 5]]
        self.assertEqual(g1.threshold(d, 4, "ge")[0], [None, 0, 1, 1])
        self.assertEqual(g1.threshold(d, 4, "gt")[0], [None, 0, 0, 1])


class TestLoadHex(unittest.TestCase):
    def test_repo_test_hex(self):
        path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Test.hex")
        img = g1.load_hex(path)
        self.assertEqual((len(img), len(img[0])), (128, 128))


if __name__ == "__main__":
    unittest.main()
