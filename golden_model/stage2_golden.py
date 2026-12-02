#!/usr/bin/env python
"""Python golden model for Stage 2 feature extraction (parallel shape recognition).

Input: the Stage 1 edge stream (x, y, edge_pixel) in raster order, valid region 124 x 124.
Everything below is computed in ONE pass over the stream, with no edge-frame storage,
so it maps directly onto hardware:

Integral projection unit (per-row / per-column counters, arrays of W entries):
    P_H[y]  = number of edge pixels in row y      (row counter, written at row end)
    P_V[x]  = number of edge pixels in column x   (read-modify-write array)

Multiplierless extent unit:
    Xmin, Xmax, Ymin, Ymax, N_pixels                       (global, comparators + counter)
    RL[y], RR[y] = leftmost / rightmost edge x in row y    (row extent, written at row end)
    CT[x], CB[x] = topmost / bottommost edge y in column x (column extent arrays)

After frame_end the hardware shape decision reads a few array entries at rows/columns
placed at k/8 of the bounding box (k*H/8 by shift-add, no multiplier) and compares
widths/heights with shift-add fractions of W/H. This module only extracts and reports
features; the decision tree is designed from experiments and approved separately.

Pure Python standard library.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage1_golden as g1  # noqa: E402

NONE_VAL = None


def extract_features(edge_stream, width=g1.IMG_WIDTH, height=g1.IMG_HEIGHT):
    """Mot luot qua luong (x, y, e). Tra ve dict feature (giong cac thanh ghi / mang trong HW)."""
    f = {
        "xmin": None, "xmax": None, "ymin": None, "ymax": None, "n": 0,
        "ph": [0] * height, "pv": [0] * width,
        "rl": [None] * height, "rr": [None] * height,
        "ct": [None] * width, "cb": [None] * width,
    }
    for x, y, e in edge_stream:
        if not e:
            continue
        f["n"] += 1
        f["xmin"] = x if f["xmin"] is None else min(f["xmin"], x)
        f["xmax"] = x if f["xmax"] is None else max(f["xmax"], x)
        f["ymin"] = y if f["ymin"] is None else f["ymin"]       # raster: dong dau tien gap edge
        f["ymax"] = y
        f["ph"][y] += 1
        f["pv"][x] += 1
        if f["rl"][y] is None:
            f["rl"][y] = x                                       # edge dau tien trong dong
        f["rr"][y] = x                                           # edge cuoi cung trong dong
        if f["ct"][x] is None:
            f["ct"][x] = y                                       # edge dau tien trong cot
        f["cb"][x] = y                                           # edge cuoi cung trong cot
    return f


def bbox(f):
    if f["n"] == 0:
        return None
    return f["xmin"], f["xmax"], f["ymin"], f["ymax"]


def frac_index(lo, size, k):
    """lo + (size * k) >> 3 voi k = 0..8, tinh bang shift-add (k*size = tong cac size << i)."""
    acc = 0
    for i in range(4):
        if (k >> i) & 1:
            acc += size << i
    return lo + (acc >> 3)


def row_width(f, y):
    if f["rl"][y] is None:
        return 0
    return f["rr"][y] - f["rl"][y] + 1


def col_height(f, x):
    if f["ct"][x] is None:
        return 0
    return f["cb"][x] - f["ct"][x] + 1


def profiles(f):
    """Do rong dong tai k/8 chieu cao bbox va chieu cao cot tai k/8 chieu rong (k = 1..7)."""
    b = bbox(f)
    if b is None:
        return None
    x0, x1, y0, y1 = b
    w, h = x1 - x0 + 1, y1 - y0 + 1
    rows = [frac_index(y0, h, k) for k in range(1, 8)]
    cols = [frac_index(x0, w, k) for k in range(1, 8)]
    return {
        "w": w, "h": h, "n": f["n"],
        "row_y": rows, "row_w": [row_width(f, y) for y in rows],
        "col_x": cols, "col_h": [col_height(f, x) for x in cols],
        "row_l": [f["rl"][y] for y in rows], "row_r": [f["rr"][y] for y in rows],
    }


def run(img, t, rnd=True):
    """Stage 1 + trich xuat feature Stage 2 cho mot anh."""
    _, _, e = g1.run_stage1(img, t, "none", "ge", rnd)
    f = extract_features(g1.valid_stream(e), len(img[0]), len(img))
    return e, f, profiles(f)


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="Stage 2 feature extraction golden model")
    ap.add_argument("hex")
    ap.add_argument("-t", "--threshold", type=int, required=True)
    a = ap.parse_args(argv)
    img = g1.load_hex(a.hex)
    _, f, p = run(img, a.threshold)
    if p is None:
        print("no edge pixels")
        return 0
    print("bbox x=%d..%d y=%d..%d  W=%d H=%d  N=%d" % (f["xmin"], f["xmax"], f["ymin"], f["ymax"], p["w"], p["h"], p["n"]))
    print("row width at k/8 H :", p["row_w"])
    print("col height at k/8 W:", p["col_h"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
