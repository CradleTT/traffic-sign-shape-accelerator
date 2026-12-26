#!/usr/bin/env python
"""Thuc nghiem feature Stage 2 tren bo anh co nhan (chay tu thu muc goc repo).

    python golden_model/stage2_explore.py DATASET_DIR [--labels DATASET_DIR/labels.txt] [-t 3 4 5] [--png out.png]

In bang feature (ty le do rong dong / W tai k/8 chieu cao, ty le chieu cao cot / H tai k/8 chieu rong)
cho moi anh va moi edge threshold, de thiet ke hardware shape decision tu du lieu that.
--png ve edge map + bbox cua tung anh (can Pillow, chi de xem).
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage1_golden as g1  # noqa: E402
import stage2_golden as g2  # noqa: E402


def read_labels(path):
    """Moi dong: name shape shape_class ... (bo qua dong '#')."""
    out = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            tok = line.split()
            out.append((tok[0], tok[1], tok[2]))
    return out


def fmt_ratio(vals, ref):
    return " ".join("%4.2f" % (v / ref) if ref else " -- " for v in vals)


def edge_png(results, path, scale=2):
    from PIL import Image, ImageDraw
    n = len(results)
    cols = 7
    rows = (n + cols - 1) // cols
    cell = 128 * scale + 4
    sheet = Image.new("RGB", (cols * cell, rows * (cell + 14)), (40, 40, 40))
    d = ImageDraw.Draw(sheet)
    for i, (name, shape, e, f) in enumerate(results):
        im = Image.new("RGB", (128, 128), (0, 0, 0))
        px = im.load()
        for y, row in enumerate(e):
            for x, v in enumerate(row):
                if v == 1:
                    px[x, y] = (255, 255, 255)
                elif v is None:
                    px[x, y] = (60, 0, 0)
        im = im.resize((128 * scale, 128 * scale), Image.NEAREST)
        ox, oy = (i % cols) * cell + 2, (i // cols) * (cell + 14) + 14
        sheet.paste(im, (ox, oy))
        if f["n"]:
            d.rectangle([ox + f["xmin"] * scale, oy + f["ymin"] * scale,
                         ox + (f["xmax"] + 1) * scale - 1, oy + (f["ymax"] + 1) * scale - 1], outline=(0, 200, 255))
        d.text((ox, oy - 13), "%s (%s)" % (name, shape), fill=(255, 255, 0))
    sheet.save(path)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("dataset")
    ap.add_argument("--labels")
    ap.add_argument("-t", "--thresholds", type=int, nargs="+", default=[3, 4, 5])
    ap.add_argument("--png", help="write edge-map contact sheet for the first threshold")
    a = ap.parse_args(argv)
    labels = read_labels(a.labels or os.path.join(a.dataset, "labels.txt"))

    for t in a.thresholds:
        print("=== edge threshold T = %d ===" % t)
        print("%-8s %-9s %3s %3s %5s  row_w/W at k/8 H (k=1..7)            col_h/H at k/8 W (k=1..7)" %
              ("name", "shape", "W", "H", "N"))
        results = []
        for name, shape, _ in labels:
            img = g1.load_hex(os.path.join(a.dataset, name + ".hex"))
            e, f, p = g2.run(img, t)
            results.append((name, shape, e, f))
            if p is None:
                print("%-8s %-9s  no edges" % (name, shape))
                continue
            print("%-8s %-9s %3d %3d %5d  %s   %s" % (name, shape, p["w"], p["h"], p["n"],
                                                     fmt_ratio(p["row_w"], p["w"]), fmt_ratio(p["col_h"], p["h"])))
        if a.png and t == a.thresholds[0]:
            edge_png(results, a.png)
            print("wrote", a.png)
    return 0


if __name__ == "__main__":
    sys.exit(main())
