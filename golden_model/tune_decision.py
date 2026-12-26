#!/usr/bin/env python
"""Tune nguong hardware shape decision bang cross-validation (chay tu thu muc goc repo).

    python golden_model/tune_decision.py [dataset] [-t 3] [--folds 0]

Buoc 1: chay golden model Stage 1 + Stage 2 mot lan cho moi anh, luu W, H, r1, r2, r4, r8
        (cac gia tri nay khong phu thuoc nguong q, nen grid search rat nhanh).
Buoc 2: grid search Q_MID, Q_TOP, Q_DIA, Q_OCT (q/16, q = 1..16) tren toan bo anh:
        chon bo co accuracy cao nhat, hoa thi chon bo co margin nho nhat lon nhat.
Buoc 3: cross-validation (--folds 0 = leave-one-out, k > 1 = k-fold phan tang theo nhan):
        tune tren phan train, do tren phan test -> uoc luong accuracy that (khong overfit).
In them ma tran nham lan va margin cua tung nguong de biet nguong nao sat.
Chi dung so nguyen va phep so sanh (r << 4) vs q*W giong RTL.
"""
import argparse
import itertools
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage1_golden as g1  # noqa: E402
import stage2_golden as g2  # noqa: E402
from stage2_explore import read_labels  # noqa: E402

QS = range(1, 17)
NAMES = {0: "none", 1: "tri", 2: "cir", 3: "sq", 4: "dia", 5: "oct", 7: "unc"}


def features(dataset, t):
    """Tra ve list (name, label, early_class|None, w, r1, r2, r4, r8)."""
    out = []
    for name, _, label in read_labels(os.path.join(dataset, "labels.txt")):
        img = g1.load_hex(os.path.join(dataset, "hex", name + ".hex"))
        _, f, _ = g2.run(img, t)
        cls, d = g2.decide(f)
        early = cls if "r1" not in d else None        # 000 / 111 quyet dinh truoc cay
        out.append((name, int(label, 2), early, d.get("w", 0),
                    d.get("r1", 0), d.get("r2", 0), d.get("r4", 0), d.get("r8", 0)))
    return out


def classify(s, q):
    """Cay quyet dinh giong hardware_shape_decision.v; tra ve (class, margin) voi margin = |r*16 - q*W| / W."""
    _, _, early, w, r1, r2, r4, r8 = s
    if early is not None:
        return early, 99.0
    qm, qt, qd, qo = q
    steps = ((r8, qm, False, g2.CLS_TRI), (r1, qt, True, g2.CLS_SQ),
             (r2, qd, False, g2.CLS_DIA), (r4, qo, False, g2.CLS_OCT))
    margin = 99.0
    for r, qq, ge, cls in steps:
        diff = (r << 4) - qq * w
        hit = diff >= 0 if ge else diff < 0
        margin = min(margin, abs(diff) / w)
        if hit:
            return cls, margin
    return g2.CLS_CIR, margin


def tune(samples):
    """Grid search: accuracy cao nhat, roi margin nho nhat lon nhat."""
    best, best_key = None, None
    for q in itertools.product(QS, repeat=4):
        ok, mmin = 0, 99.0
        for s in samples:
            c, m = classify(s, q)
            if c == s[1]:
                ok += 1
                mmin = min(mmin, m)
        key = (ok, mmin)
        if best_key is None or key > best_key:
            best, best_key = q, key
    return best, best_key


def folds(samples, k):
    if k <= 0 or k >= len(samples):
        return [[i] for i in range(len(samples))]
    by = {}
    for i, s in enumerate(samples):
        by.setdefault(s[1], []).append(i)
    out = [[] for _ in range(k)]
    j = 0
    for lab in sorted(by):
        for i in by[lab]:
            out[j % k].append(i)
            j += 1
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("dataset", nargs="?", default="dataset")
    ap.add_argument("-t", "--threshold", type=int, default=3)
    ap.add_argument("--folds", type=int, default=0, help="0 = leave-one-out")
    a = ap.parse_args(argv)
    S = features(a.dataset, a.threshold)
    n = len(S)

    cur = (g2.DECISION_PARAMS[k] for k in ("q_mid", "q_top", "q_dia", "q_oct"))
    cur = tuple(cur)
    ok_cur = sum(classify(s, cur)[0] == s[1] for s in S)
    print("Anh: %d   nguong hien tai Q_MID/Q_TOP/Q_DIA/Q_OCT = %s  -> %d/%d" % (n, cur, ok_cur, n))

    q, (ok, m) = tune(S)
    print("Tune tren toan bo: %s -> %d/%d (%.1f %%), margin nho nhat %.2f/16 W" % (q, ok, n, 100.0 * ok / n, m))

    cv_ok, wrong = 0, []
    for test in folds(S, a.folds):
        train = [S[i] for i in range(n) if i not in test]
        qf, _ = tune(train)
        for i in test:
            c, _ = classify(S[i], qf)
            if c == S[i][1]:
                cv_ok += 1
            else:
                wrong.append((S[i][0], NAMES.get(c, c), qf))
    tag = "leave-one-out" if a.folds <= 0 else "%d-fold" % a.folds
    print("Cross-validation (%s): %d/%d (%.1f %%)" % (tag, cv_ok, n, 100.0 * cv_ok / n))
    for w in wrong:
        print("  sai: %-8s -> %-4s (nguong tune tren phan train: %s)" % w)

    labs = sorted({s[1] for s in S} | {classify(s, q)[0] for s in S})
    print("Ma tran nham lan voi nguong tune toan bo (hang = nhan, cot = du doan):")
    print("      " + " ".join("%5s" % NAMES.get(c, c) for c in labs))
    for r in labs:
        row = [sum(1 for s in S if s[1] == r and classify(s, q)[0] == c) for c in labs]
        print("%5s " % NAMES.get(r, r) + " ".join("%5d" % v for v in row))
    return 0


if __name__ == "__main__":
    sys.exit(main())
