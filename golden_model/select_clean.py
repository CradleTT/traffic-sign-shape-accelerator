#!/usr/bin/env python
"""Loc anh nen sach cho bo test (chay tu thu muc goc repo).

    python golden_model/select_clean.py SRC_DATASET [--cut 0.20] [-t 3] [--out labels_clean.txt]

Tieu chi (khong dung nhan): chay golden model Stage 1 voi edge threshold T, tinh ti le pixel edge
trong dai vien 8 px cua vung edge hop le (x hoac y < 10 hoac > W-11). Anh co ti le <= cut la
"nen sach". Nen nhieu texture (cay la, toa nha) tao edge khap khung va lam hong bbox / RL, RR,
nen thiet ke hardware shape decision hien tai chi danh gia tren anh nen sach (gioi han ghi trong README).

In ti le cua tung anh (tang dan) va ghi file labels chi gom anh duoc giu.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage1_golden as g1  # noqa: E402

BAND = 8


def border_density(img, t):
    """Ti le edge trong dai vien BAND px cua vung hop le (2..W-3)."""
    w, h = len(img[0]), len(img)
    _, _, e = g1.run_stage1(img, t, "none", "ge", True)
    tot = hit = 0
    for x, y, v in g1.valid_stream(e):
        if x < 2 + BAND or x > w - 3 - BAND or y < 2 + BAND or y > h - 3 - BAND:
            tot += 1
            hit += v
    return hit / tot


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("dataset")
    ap.add_argument("--cut", type=float, default=0.20)
    ap.add_argument("-t", "--threshold", type=int, default=3)
    ap.add_argument("--out", default=None, help="mac dinh <dataset>/labels_clean.txt")
    a = ap.parse_args(argv)
    lines = open(os.path.join(a.dataset, "labels.txt")).read().splitlines()
    rows = []
    for ln in lines:
        if ln.startswith("#") or not ln.strip():
            continue
        name = ln.split()[0]
        img = g1.load_hex(os.path.join(a.dataset, "hex", name + ".hex"))
        rows.append((border_density(img, a.threshold), name, ln))
    rows.sort()
    for d, name, _ in rows:
        print("%.3f %-8s %s" % (d, name, "giu" if d <= a.cut else "-"))
    keep = {name for d, name, _ in rows if d <= a.cut}
    out = a.out or os.path.join(a.dataset, "labels_clean.txt")
    with open(out, "w", newline="\n") as f:
        for ln in lines:
            if ln.startswith("#") or ln.split()[0] in keep:
                f.write(ln + "\n")
    print("Giu %d / %d anh (cut %.2f) -> %s" % (len(keep), len(rows), a.cut, out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
