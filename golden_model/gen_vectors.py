#!/usr/bin/env python
"""Sinh vector golden cho cac testbench Stage 1 (chay tu thu muc goc repo).

    python golden_model/gen_vectors.py [--hex Test.hex] [-t 4]

Ghi vao golden_model/vectors/:
    gauss_vectors.txt   p01 p10 p11 p12 p21 g            (Convolution_Engine, Gaussian cross)
    grad_vectors.txt    T p01 p10 p12 p21 d e            (gradient_cross_engine, nhom theo T)
    test_gauss.txt      x y g    luong Gaussian cua Test.hex (vung 1..W-2)
    test_grad.txt       x y d    luong gradient (vung 2..W-3, 124x124)
    test_edge.txt       x y e    luong edge_pixel voi threshold -t (mac dinh 4, chi de kiem tra)
"""
import argparse
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage1_golden as g1  # noqa: E402

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vectors")
SEED = 20261201          # Co dinh seed de vector lap lai duoc
N_RANDOM = 2000


def write_stream(path, stream):
    with open(path, "w") as f:
        for x, y, v in stream:
            f.write("%d %d %d\n" % (x, y, v))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--hex", default="Test.hex")
    ap.add_argument("-t", "--threshold", type=int, default=4,
                    help="threshold used only for the test stream (NOT a design decision)")
    a = ap.parse_args(argv)
    os.makedirs(OUT_DIR, exist_ok=True)
    rng = random.Random(SEED)

    # 1) Vector Gaussian cross: goc (0, 15) + ngau nhien
    vecs = [(0, 0, 0, 0, 0), (15, 15, 15, 15, 15), (0, 0, 1, 0, 0), (0, 0, 15, 0, 0), (15, 15, 0, 15, 15)]
    vecs += [tuple(rng.randrange(16) for _ in range(5)) for _ in range(N_RANDOM)]
    with open(os.path.join(OUT_DIR, "gauss_vectors.txt"), "w") as f:
        for p01, p10, p11, p12, p21 in vecs:
            f.write("%d %d %d %d %d %d\n" % (p01, p10, p11, p12, p21,
                                             g1.gaussian_cross_px(p01, p10, p11, p12, p21)))

    # 2) Vector Gradient cross + threshold, nhom theo T (T giu co dinh trong moi nhom)
    gv = [(0, 0, 0, 0), (0, 15, 15, 0), (15, 0, 0, 15), (0, 0, 15, 15), (15, 15, 0, 0)]
    gv += [tuple(rng.randrange(16) for _ in range(4)) for _ in range(N_RANDOM // 4)]
    with open(os.path.join(OUT_DIR, "grad_vectors.txt"), "w") as f:
        for t in (0, 1, 3, 4, 5, 15, 30, 31):
            for p01, p10, p12, p21 in gv:
                d = g1.gradient_cross_px(p01, p10, p12, p21)
                f.write("%d %d %d %d %d %d %d\n" % (t, p01, p10, p12, p21, d, 1 if d >= t else 0))

    # 3) Luong day du tu anh
    img = g1.load_hex(a.hex)
    g, d, e = g1.run_stage1(img, a.threshold)
    write_stream(os.path.join(OUT_DIR, "test_gauss.txt"), g1.valid_stream(g))
    write_stream(os.path.join(OUT_DIR, "test_grad.txt"), g1.valid_stream(d))
    write_stream(os.path.join(OUT_DIR, "test_edge.txt"), g1.valid_stream(e))
    print("wrote vectors to", OUT_DIR)
    return 0


if __name__ == "__main__":
    sys.exit(main())
