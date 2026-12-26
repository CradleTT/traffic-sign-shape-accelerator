#!/usr/bin/env python
"""Sinh vector golden cho unit testbench Stage 2 (chay tu thu muc goc repo).

    python golden_model/gen_stage2_vectors.py

Ghi vao golden_model/vectors/ (dung chung cho TestIntegralProjection, TestExtentUnit, TestShapeDecision):
    s2_edges.txt     dong 1: so case N. Moi case: 124 dong, moi dong la ban do edge cua mot dong anh
                     y = 2..125 duoi dang so hex 124 bit (bit i = edge tai x = 2 + i).
    s2_features.txt  moi case:
                     dong 1: max_ph max_pv x_min x_max y_min y_max n_pixels   (-1 neu khong co edge)
                     128 dong: i ph[i] pv[i] has[i] rl[i] rr[i]               (rl/rr = 0 neu has = 0)
                     dong cuoi: class x0 x1 y0 y1 r1 r2 r4 r8                 (-1 neu khong tinh)
Cac case: Test.hex (T = 3), khung trong, vat qua nho, thanh ngang / doc hep, chu nhat dai, 5 hinh ve (tam giac, tron,
vuong, thoi, bat giac deu, bat giac cat goc sau), nhieu ngau nhien, toan bo la edge. Hinh ve chi de kiem tra tung khoi,
KHONG dung de do accuracy (accuracy do tren anh that, xem README).
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage1_golden as g1  # noqa: E402
import stage2_golden as g2  # noqa: E402

OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "vectors")
W = H = 128
T = 3
SEED = 20261203


def draw(inside, fg=12, bg=3):
    """Anh 4 bit: pixel trong hinh = fg, ngoai = bg."""
    return [[fg if inside(x, y) else bg for x in range(W)] for y in range(H)]


def poly(pts):
    """Ham kiem tra diem trong da giac loi (dau tich co huong)."""
    def inside(x, y):
        s = None
        for i in range(len(pts)):
            (ax, ay), (bx, by) = pts[i], pts[(i + 1) % len(pts)]
            c = (bx - ax) * (y - ay) - (by - ay) * (x - ax)
            if c != 0:
                if s is None:
                    s = c > 0
                elif (c > 0) != s:
                    return False
        return True
    return inside


def ring(shape, c, r, b):
    """Vien day b pixel: trong hinh ban kinh r nhung ngoai hinh ban kinh r - b."""
    return lambda x, y: shape(x, y, r) and not shape(x, y, r - b)


def tri_in(x, y, rr, c=64):
    return poly([(c, c - rr), (c + rr, c + rr - 8), (c - rr, c + rr - 8)])(x, y)


def oct_in(x, y, rr, c=64):
    return poly([(c + rr * math.cos(math.radians(22.5 + 45 * k)), c + rr * math.sin(math.radians(22.5 + 45 * k)))
                 for k in range(8)])(x, y)


def oct_cut(x, y, rr, c=64):
    a = int(0.72 * rr)
    return poly([(c - rr + a, c - rr), (c + rr - a, c - rr), (c + rr, c - rr + a), (c + rr, c + rr - a),
                 (c + rr - a, c + rr), (c - rr + a, c + rr), (c - rr, c + rr - a), (c - rr, c - rr + a)])(x, y)


def edge_map_from_img(img):
    _, _, e = g1.run_stage1(img, T, "none", "ge", True)
    return [[e[y][x] for x in range(2, W - 2)] for y in range(2, H - 2)]


def cases():
    out = []
    out.append(("test_hex", edge_map_from_img(g1.load_hex("Test.hex"))))
    out.append(("empty", [[0] * 124 for _ in range(124)]))
    out.append(("small", edge_map_from_img(draw(lambda x, y: 60 <= x < 70 and 60 <= y < 70))))
    out.append(("flat_bar", edge_map_from_img(draw(lambda x, y: 40 <= x < 80 and 60 <= y < 68))))   # W >= 16, H < 16
    out.append(("tall_bar", edge_map_from_img(draw(lambda x, y: 60 <= x < 68 and 40 <= y < 80))))   # W < 16, H >= 16
    out.append(("long_rect", edge_map_from_img(draw(lambda x, y: 14 <= x < 114 and 50 <= y < 80))))
    # Hinh co vien day (giong bien bao that: vien do / xanh quanh nen trang)
    c, r, b = 64, 52, 12
    out.append(("triangle", edge_map_from_img(draw(ring(tri_in, c, r, b)))))
    out.append(("circle", edge_map_from_img(draw(ring(lambda x, y, rr: (x - c) ** 2 + (y - c) ** 2 <= rr * rr, c, r, b)))))
    out.append(("square", edge_map_from_img(draw(ring(lambda x, y, rr: abs(x - c) <= rr and abs(y - c) <= rr, c, r, b)))))
    out.append(("diamond", edge_map_from_img(draw(ring(lambda x, y, rr: abs(x - c) + abs(y - c) <= rr, c, r, b)))))
    # Bat giac deu: golden model xep vao circle (r4 = 0.94 W > 14/16), giu lai de ghi nhan gioi han nay
    out.append(("octagon_regular", edge_map_from_img(draw(ring(oct_in, c, r, b)))))
    # Bat giac cat goc sau hon (goc cat 0.36 canh) de phu nhanh 101 cua cay quyet dinh
    out.append(("octagon_cut", edge_map_from_img(draw(ring(oct_cut, c, r, b)))))
    rng = random.Random(SEED)
    out.append(("noise", [[1 if rng.random() < 0.3 else 0 for _ in range(124)] for _ in range(124)]))
    out.append(("all_edges", [[1] * 124 for _ in range(124)]))
    return out


def stream(em):
    return [(x + 2, y + 2, em[y][x]) for y in range(124) for x in range(124)]


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    cs = cases()
    with open(os.path.join(OUT_DIR, "s2_edges.txt"), "w", newline="\n") as fe, \
         open(os.path.join(OUT_DIR, "s2_features.txt"), "w", newline="\n") as ff:
        fe.write("%d\n" % len(cs))
        for name, em in cs:
            for row in em:
                v = 0
                for i, b in enumerate(row):
                    v |= (b & 1) << i
                fe.write("%031x\n" % v)
            f = g2.extract_features(stream(em), W, H)
            n = f["n"]
            ff.write("%d %d %d %d %d %d %d\n" % (
                max(f["ph"]), max(f["pv"]),
                f["xmin"] if n else -1, f["xmax"] if n else -1,
                f["ymin"] if n else -1, f["ymax"] if n else -1, n))
            for i in range(128):
                has = f["rl"][i] is not None
                ff.write("%d %d %d %d %d %d\n" % (i, f["ph"][i], f["pv"][i], int(has),
                                                 f["rl"][i] if has else 0, f["rr"][i] if has else 0))
            cls, d = g2.decide(f)
            ff.write("%d %s\n" % (cls, " ".join(str(d.get(k, -1)) for k in
                                                ("x0", "x1", "y0", "y1", "r1", "r2", "r4", "r8"))))
            print("%-10s n=%5d class=%s %s" % (name, n, format(cls, "03b"), d))
    print("ghi %d case vao %s" % (len(cs), OUT_DIR))


if __name__ == "__main__":
    main()
