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


# ---------------------------------------------------------------------------
# Hardware shape decision (thiet ke da duyet 2026-12-02, nguong la tham so)
# ---------------------------------------------------------------------------
# Ma shape_class 3-bit
CLS_NONE, CLS_TRI, CLS_CIR, CLS_SQ, CLS_DIA, CLS_OCT, CLS_UNC = 0b000, 0b001, 0b010, 0b011, 0b100, 0b101, 0b111

DECISION_PARAMS = {
    "trim_shift": 3,    # giu dong/cot co P >= max(P) >> 3 (loc nen bang integral projection)
    "min_size": 16,     # W hoac H < 16 px -> 000 none
    "q_mid": 13,        # r8 < 13/16 W -> tam giac
    "q_top": 11,        # r1 >= 11/16 W -> vuong
    "q_dia": 7,         # r2 < 7/16 W -> thoi
    "q_oct": 14,        # r4 < 14/16 W -> bat giac, nguoc lai tron
    "band": 2,          # lay max do rong trong +-2 dong quanh diem lay mau
}


def trimmed_bounds(f, shift):
    """Bien da loc nen: dong dau/cuoi co P_H >= max(P_H) >> shift (toi thieu 1), tuong tu cot."""
    mh, mv = max(f["ph"]), max(f["pv"])
    if mh == 0:
        return None
    th, tv = max(1, mh >> shift), max(1, mv >> shift)
    ys = [y for y, v in enumerate(f["ph"]) if v >= th]
    xs = [x for x, v in enumerate(f["pv"]) if v >= tv]
    return xs[0], xs[-1], ys[0], ys[-1]


def clamped_width(f, y, x0, x1):
    """Do rong dong y kep trong [x0, x1] (0 neu dong khong co edge hoac ngoai khoang)."""
    if f["rl"][y] is None:
        return 0
    l, r = max(f["rl"][y], x0), min(f["rr"][y], x1)
    return r - l + 1 if r >= l else 0


def decide(f, prm=DECISION_PARAMS):
    """Tra ve (shape_class, debug dict). Giong het hardware_shape_decision.v."""
    b = trimmed_bounds(f, prm["trim_shift"])
    if b is None:
        return CLS_NONE, {}
    x0, x1, y0, y1 = b
    w, h = x1 - x0 + 1, y1 - y0 + 1
    dbg = {"x0": x0, "x1": x1, "y0": y0, "y1": y1, "w": w, "h": h}
    if w < prm["min_size"] or h < prm["min_size"]:
        return CLS_NONE, dbg
    if w > (h << 1) or h > (w << 1):
        return CLS_UNC, dbg
    r = {}
    for k, s in ((1, 4), (2, 3), (4, 2), (8, 1)):          # y0 + (H*k)>>4 = y0 + (H >> s)
        yc = y0 + (h >> s)
        r[k] = max(clamped_width(f, min(max(yc + j, y0), y1), x0, x1)
                   for j in range(-prm["band"], prm["band"] + 1))
    dbg.update({"r1": r[1], "r2": r[2], "r4": r[4], "r8": r[8]})
    # So sanh r/W < q/16  <=>  (r << 4) < q*W  (q*W la hang so * bien, lam bang shift-add)
    if (r[8] << 4) < prm["q_mid"] * w:
        return CLS_TRI, dbg
    if (r[1] << 4) >= prm["q_top"] * w:
        return CLS_SQ, dbg
    if (r[2] << 4) < prm["q_dia"] * w:
        return CLS_DIA, dbg
    if (r[4] << 4) < prm["q_oct"] * w:
        return CLS_OCT, dbg
    return CLS_CIR, dbg


def classify(img, t=3, prm=DECISION_PARAMS):
    """Stage 1 + Stage 2 day du cho mot anh -> (shape_class, debug)."""
    _, f, _ = run(img, t)
    return decide(f, prm)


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
    c, dbg = decide(f)
    print("shape_class = %s  %s" % (format(c, "03b"), dbg))
    return 0


if __name__ == "__main__":
    sys.exit(main())
