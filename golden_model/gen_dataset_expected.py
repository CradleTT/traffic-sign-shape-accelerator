#!/usr/bin/env python
"""Sinh ket qua ky vong cho testbench he thong tu bo anh co nhan (chay tu thu muc goc repo).

    python golden_model/gen_dataset_expected.py [dataset] [-t 3]

Doc dataset/labels.txt va dataset/hex/<name>.hex, chay golden model Stage 1 + Stage 2, ghi
dataset/tb_expected.txt, moi dong:
    name label golden_class x0 x1 y0 y1 r1 r2 r4 r8
(label, golden_class la so thap phan cua ma 3-bit; truong khong tinh duoc ghi -1).
Bo anh chi luu noi bo, khong dua len repo.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage1_golden as g1  # noqa: E402
import stage2_golden as g2  # noqa: E402
from stage2_explore import read_labels  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("dataset", nargs="?", default="dataset")
    ap.add_argument("-t", "--threshold", type=int, default=3)
    a = ap.parse_args(argv)
    hexdir = os.path.join(a.dataset, "hex")
    rows, ok = [], 0
    for name, shape, label in read_labels(os.path.join(a.dataset, "labels.txt")):
        img = g1.load_hex(os.path.join(hexdir, name + ".hex"))
        c, d = g2.classify(img, a.threshold)
        lab = int(label, 2)
        ok += (c == lab)
        vals = [d.get(k, -1) for k in ("x0", "x1", "y0", "y1", "r1", "r2", "r4", "r8")]
        rows.append("%s %d %d %s" % (name, lab, c, " ".join(str(v) for v in vals)))
        print("%-8s label=%s golden=%s %s" % (name, label, format(c, "03b"), "" if c == lab else "MISS"))
    out = os.path.join(a.dataset, "tb_expected.txt")
    with open(out, "w") as f:
        f.write("\n".join(rows) + "\n")
    print("golden accuracy %d/%d = %.1f%%, wrote %s" % (ok, len(rows), 100.0 * ok / len(rows), out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
