#!/usr/bin/env python
"""Python golden model for Stage 1 (bit-accurate to the intended RTL).

Pipeline (approximate calculating, multiplierless):
    4-bit image -> Gaussian cross (shift-add, round, >>3) -> Gradient cross -> threshold -> edge_pixel (1-bit)

    Gaussian cross:  s = (p11 << 2) + p01 + p10 + p12 + p21 ;  g = (s + 4) >> 3  (0..15, rounding)
    Gradient cross:  d = |p12 - p10| + |p21 - p01|                                (0..30)
    Threshold:       edge = (d >= T)   (or d > T, configurable)                   (1-bit)

Border handling (open decision, configurable):
    --grad-border none      : no padding; each 3x3 stage drops 1 px -> valid region (W-4) x (H-4) = 124x124
    --grad-border zero      : smoothed image padded with 0 at its border -> valid region (W-2) x (H-2) = 126x126
    --grad-border replicate : smoothed image padded by edge replication -> 126x126

Output coordinates (x, y) are the coordinates of the window centre in the ORIGINAL image.
Pure Python standard library only (no numpy), so it runs on any Python 3.
"""

import argparse
import sys

# Kich thuoc anh mac dinh (khop IMG_WIDTH / IMG_HEIGHT trong RTL)
IMG_WIDTH = 128
IMG_HEIGHT = 128
PIXEL_MAX = 15  # pixel 4-bit unsigned


# ---------------------------------------------------------------------------
# Doc / ghi file .hex (moi dong 1 pixel hex, thu tu raster)
# ---------------------------------------------------------------------------
def load_hex(path, width=IMG_WIDTH, height=IMG_HEIGHT):
    """Doc file .hex -> list 2D img[y][x] (gia tri 0..15)."""
    vals = []
    with open(path) as f:
        for line in f:
            tok = line.split("//")[0].strip()
            if not tok:
                continue
            vals.append(int(tok, 16))
    if len(vals) != width * height:
        raise ValueError("%s: expected %d pixels, got %d" % (path, width * height, len(vals)))
    for v in vals:
        if v < 0 or v > PIXEL_MAX:
            raise ValueError("%s: pixel %d out of 4-bit range" % (path, v))
    return [vals[y * width:(y + 1) * width] for y in range(height)]


# ---------------------------------------------------------------------------
# Tang 1: Gaussian cross (shift-add, khong nhan)
# ---------------------------------------------------------------------------
def gaussian_cross_px(p01, p10, p11, p12, p21, rnd=True):
    """Gaussian cross [0 1 0; 1 4 1; 0 1 0] / 8 bang dich bit.

    rnd=True : lam tron (s + 4) >> 3 (lua chon da duyet, them 1 phep cong hang so)
    rnd=False: cat cut s >> 3 (chi dung de so sanh)
    """
    s = (p11 << 2) + p01 + p10 + p12 + p21   # 0..120, khong am
    g = (s + 4) >> 3 if rnd else s >> 3      # 0..15 ((120 + 4) >> 3 = 15)
    # Bao hoa [0, 15] (ve ly thuyet khong vuot, giu lai cho giong RTL)
    return 0 if g < 0 else (PIXEL_MAX if g > PIXEL_MAX else g)


def gaussian_cross(img, rnd=True):
    """Tra ve anh lam muot G (cung kich thuoc), G[y][x] = None ngoai vung hop le."""
    h, w = len(img), len(img[0])
    out = [[None] * w for _ in range(h)]
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            out[y][x] = gaussian_cross_px(img[y - 1][x], img[y][x - 1], img[y][x],
                                          img[y][x + 1], img[y + 1][x], rnd)
    return out


# ---------------------------------------------------------------------------
# Tang 2: Gradient cross |p12 - p10| + |p21 - p01|
# ---------------------------------------------------------------------------
def gradient_cross_px(p01, p10, p12, p21):
    """Do lon gradient xap xi (L1) chi dung phep tru, tri tuyet doi va cong."""
    return abs(p12 - p10) + abs(p21 - p01)   # 0..30 (5-bit)


def _pad(g, mode):
    """Padding vien anh lam muot cho che do 126x126. mode: zero | replicate."""
    h, w = len(g), len(g[0])
    out = [row[:] for row in g]
    for y in range(h):
        for x in range(w):
            if out[y][x] is not None:
                continue
            if mode == "zero":
                out[y][x] = 0
            else:  # replicate: lay pixel hop le gan nhat
                yy = min(max(y, 1), h - 2)
                xx = min(max(x, 1), w - 2)
                out[y][x] = g[yy][xx]
    return out


def gradient_cross(g, border="none"):
    """Tra ve D[y][x] (0..30) hoac None ngoai vung hop le."""
    h, w = len(g), len(g[0])
    if border != "none":
        g = _pad(g, border)
        lo, hi_y, hi_x = 1, h - 2, w - 2
    else:
        lo, hi_y, hi_x = 2, h - 3, w - 3
    out = [[None] * w for _ in range(h)]
    for y in range(lo, hi_y + 1):
        for x in range(lo, hi_x + 1):
            out[y][x] = gradient_cross_px(g[y - 1][x], g[y][x - 1], g[y][x + 1], g[y + 1][x])
    return out


# ---------------------------------------------------------------------------
# Bo so sanh threshold -> edge_pixel 1-bit
# ---------------------------------------------------------------------------
def threshold(d, t, cmp="ge"):
    h, w = len(d), len(d[0])
    out = [[None] * w for _ in range(h)]
    for y in range(h):
        for x in range(w):
            v = d[y][x]
            if v is None:
                continue
            out[y][x] = 1 if (v >= t if cmp == "ge" else v > t) else 0
    return out


def run_stage1(img, t, border="none", cmp="ge", rnd=True):
    """Chay toan bo Stage 1. Tra ve (G, D, E)."""
    g = gaussian_cross(img, rnd)
    d = gradient_cross(g, border)
    e = threshold(d, t, cmp)
    return g, d, e


def valid_stream(m):
    """Luong (x, y, value) theo thu tu raster chi gom pixel hop le (giong valid=1 trong RTL)."""
    return [(x, y, v) for y, row in enumerate(m) for x, v in enumerate(row) if v is not None]


# ---------------------------------------------------------------------------
# Dinh luong approximation (so voi tinh toan so thuc)
# ---------------------------------------------------------------------------
def quantify(img, t, border, cmp, rnd=True):
    """So sanh pipeline integer (RTL) voi cung pipeline bang so thuc (khong cat cut).

    Chi do sai so do luong tu hoa (>>3, lam tron hoac cat cut); toan tu (cross mask, L1) giu nguyen.
    """
    h, w = len(img), len(img[0])
    gi, di, ei = run_stage1(img, t, border, cmp, rnd)
    # Ban so thuc
    gf = [[None] * w for _ in range(h)]
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            gf[y][x] = (4 * img[y][x] + img[y - 1][x] + img[y][x - 1] + img[y][x + 1] + img[y + 1][x]) / 8.0
    df = gradient_cross(gf, border)
    ef = threshold(df, t, cmp)

    gerr = [gf[y][x] - gi[y][x] for y in range(h) for x in range(w) if gi[y][x] is not None]
    pairs = [(ei[y][x], ef[y][x]) for y in range(h) for x in range(w) if ei[y][x] is not None]
    diff = sum(1 for a, b in pairs if a != b)
    return {
        "gauss_quant_mean_abs_err": sum(abs(e) for e in gerr) / len(gerr),
        "gauss_quant_max_abs_err": max(abs(e) for e in gerr),
        "edge_pixels_int": sum(a for a, _ in pairs),
        "edge_pixels_float": sum(b for _, b in pairs),
        "edge_mismatch": diff,
        "edge_mismatch_pct": 100.0 * diff / len(pairs),
        "valid_pixels": len(pairs),
    }


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def ascii_preview(e, step=2):
    lines = []
    for y in range(0, len(e), step):
        lines.append("".join("#" if e[y][x] == 1 else ("." if e[y][x] == 0 else " ")
                             for x in range(0, len(e[0]), step)))
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Stage 1 golden model (Gaussian cross -> Gradient cross -> threshold)")
    ap.add_argument("hex", help="input image .hex (one 4-bit hex pixel per line, raster order)")
    ap.add_argument("--width", type=int, default=IMG_WIDTH)
    ap.add_argument("--height", type=int, default=IMG_HEIGHT)
    ap.add_argument("-t", "--threshold", type=int, default=None,
                    help="edge threshold on gradient (0..30); required unless --sweep")
    ap.add_argument("--cmp", choices=["ge", "gt"], default="ge", help="edge = d >= T (ge) or d > T (gt)")
    ap.add_argument("--grad-border", choices=["none", "zero", "replicate"], default="none",
                    help="none -> 124x124 valid; zero/replicate -> 126x126 valid")
    ap.add_argument("--gauss", choices=["round", "trunc"], default="round",
                    help="Gaussian >>3: round (s+4)>>3 (approved) or trunc s>>3 (comparison only)")
    ap.add_argument("--sweep", action="store_true", help="print edge count for every threshold 0..31")
    ap.add_argument("--out", help="write expected edge stream 'x y edge' (decimal) for testbench comparison")
    ap.add_argument("--out-grad", help="write expected gradient stream 'x y d' for debugging")
    ap.add_argument("--out-gauss", help="write expected Gaussian stream 'x y g' (valid region 1..W-2)")
    ap.add_argument("--preview", action="store_true", help="print ASCII preview of the edge map")
    ap.add_argument("--quantify", action="store_true", help="report approximation error vs float pipeline")
    a = ap.parse_args(argv)

    img = load_hex(a.hex, a.width, a.height)
    rnd = a.gauss == "round"
    g = gaussian_cross(img, rnd)
    d = gradient_cross(g, a.grad_border)
    vs = valid_stream(d)
    xs = [x for x, _, _ in vs]
    ys = [y for _, y, _ in vs]
    print("input: %s  (%dx%d)  grad-border=%s  valid region x=%d..%d y=%d..%d (%dx%d)" % (
        a.hex, a.width, a.height, a.grad_border, min(xs), max(xs), min(ys), max(ys),
        max(xs) - min(xs) + 1, max(ys) - min(ys) + 1))

    if a.sweep:
        print("threshold  edge_pixels  percent")
        n = len(vs)
        for t in range(0, 32):
            c = sum(1 for _, _, v in vs if (v >= t if a.cmp == "ge" else v > t))
            print("%9d  %11d  %6.2f%%" % (t, c, 100.0 * c / n))

    if a.threshold is None:
        if not a.sweep:
            ap.error("--threshold is required (or use --sweep)")
        return 0

    e = threshold(d, a.threshold, a.cmp)
    es = valid_stream(e)
    print("threshold=%d cmp=%s edge_pixels=%d / %d" % (a.threshold, a.cmp, sum(v for _, _, v in es), len(es)))

    if a.out:
        with open(a.out, "w") as f:
            for x, y, v in es:
                f.write("%d %d %d\n" % (x, y, v))
        print("wrote", a.out)
    if a.out_grad:
        with open(a.out_grad, "w") as f:
            for x, y, v in vs:
                f.write("%d %d %d\n" % (x, y, v))
        print("wrote", a.out_grad)
    if a.out_gauss:
        with open(a.out_gauss, "w") as f:
            for x, y, v in valid_stream(g):
                f.write("%d %d %d\n" % (x, y, v))
        print("wrote", a.out_gauss)
    if a.preview:
        print(ascii_preview(e))
    if a.quantify:
        q = quantify(img, a.threshold, a.grad_border, a.cmp, rnd)
        for k, v in q.items():
            print("%-26s %s" % (k, ("%.4f" % v) if isinstance(v, float) else v))
    return 0


if __name__ == "__main__":
    sys.exit(main())
