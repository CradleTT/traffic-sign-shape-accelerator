#!/usr/bin/env python
"""Draw the two Stage 2 worked examples of the report (section 3.1.8).

  stage2_example_trimming : background trimming by integral projection (S_LO, S_HI)
  stage2_example_sampling : row-width sampling (S_SAMPLE)

Every number is computed by the golden model on one synthetic image: a circular sign
(radius 42, centre (64, 64)) with a dark border and one noise pixel at (6, 8).
Output: SVG files in docs/figures/report/. Convert to PNG with any browser.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "golden_model"))
import stage2_golden as g2  # noqa: E402

OUT = os.path.join(HERE, "figures", "report")
BLUE, GREEN, RED, GREY, INK, AMBER = "#257de0", "#2e8b57", "#d62728", "#b8b8b8", "#222222", "#b36b00"


def synthetic_image():
    """Anh tong hop 128x128, 4-bit: nen 10, vien 4, long bien bao 14, mot diem nhieu."""
    im = []
    for y in range(128):
        row = []
        for x in range(128):
            d = (x - 64) ** 2 + (y - 64) ** 2
            row.append(14 if d <= 34 ** 2 else 4 if d <= 42 ** 2 else 10)
        im.append(row)
    im[8][6] = 0
    return im


def text(x, y, s, size=20, anchor="start", color=INK, bold=False):
    s = s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return ('<text x="%g" y="%g" font-size="%g" text-anchor="%s" fill="%s"%s>%s</text>'
            % (x, y, size, anchor, color, ' font-weight="bold"' if bold else "", s))


def line(x0, y0, x1, y1, color=INK, w=2, dash="", arrow=False):
    return ('<path d="M%g %gL%g %g" stroke="%s" stroke-width="%g" fill="none"%s%s/>'
            % (x0, y0, x1, y1, color, w, ' stroke-dasharray="%s"' % dash if dash else "",
               ' marker-end="url(#a)"' if arrow else ""))


def rect(x, y, w, h, fill="none", stroke="none", sw=0, dash=""):
    return ('<rect x="%g" y="%g" width="%g" height="%g" fill="%s" stroke="%s" stroke-width="%g"%s/>'
            % (x, y, w, h, fill, stroke, sw, ' stroke-dasharray="%s"' % dash if dash else ""))


def save(name, w, h, body):
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" '
           'font-family="Arial, Liberation Sans, sans-serif"><defs><marker id="a" viewBox="0 0 10 10" refX="9" '
           'refY="5" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L10 5L0 10z" fill="%s"/>'
           '</marker></defs><rect width="100%%" height="100%%" fill="white"/>%s</svg>' % (w, h, w, h, BLUE, "".join(body)))
    with open(os.path.join(OUT, name + ".svg"), "w", encoding="utf-8") as f:
        f.write(svg)


def edge_map(edges, ox, oy, k):
    b = [rect(ox, oy, 128 * k, 128 * k, stroke="#777777", sw=1)]
    b += [rect(ox + x * k, oy + y * k, k, k, fill="#555555") for x, y in edges]
    return b


def box(ox, oy, k, x0, x1, y0, y1, color, dash=""):
    return rect(ox + x0 * k, oy + y0 * k, (x1 - x0 + 1) * k, (y1 - y0 + 1) * k, stroke=color, sw=3, dash=dash)


def trimming(edges, f, d):
    b = []
    thr = max(1, max(f["ph"]) >> 3)
    thr_v = max(1, max(f["pv"]) >> 3)

    def chart(top, p, t, title, lo, hi, vlo, vhi):
        ox, w, h = 50, 7.0, 4.4
        base = top + 175
        b.append(text(ox, top, "%s (threshold %d >> 3 = %d)" % (title, max(p), t), 22, bold=True))
        for i, v in enumerate(p):
            if v:
                b.append(rect(ox + i * w, base - v * h, w - 1, v * h, fill=GREEN if v >= t else RED))
        b.append(line(ox, base, ox + 128 * w, base, "#777777", 1.5))
        b.append(line(ox, base - t * h, ox + 128 * w, base - t * h, AMBER, 2, "7 5"))
        b.append(text(ox + 128 * w, base - t * h - 8, "threshold %d" % t, 19, "end", AMBER))
        ay = base + 20
        b.append(line(ox + 2 * w, ay, ox + vlo * w + 3, ay, BLUE, 3, arrow=True))
        b.append(line(ox + 126 * w, ay, ox + vhi * w + 3, ay, BLUE, 3, arrow=True))
        b.append(text(ox + vlo * w + 12, ay + 7, "%s = %d" % (lo, vlo), 21, bold=True))
        b.append(text(ox + vhi * w - 6, ay + 7, "%s = %d" % (hi, vhi), 21, "end", bold=True))
        b.append(text(ox + 2 * w, ay + 32, "S_LO: up from 2", 19, color=BLUE))
        b.append(text(ox + 126 * w, ay + 32, "S_HI: down from 125", 19, "end", BLUE))

    chart(34, f["ph"], thr, "(a) P_H: edge pixels per row y", "y0", "y1", d["y0"], d["y1"])
    chart(312, f["pv"], thr_v, "(b) P_V: edge pixels per column x",
          "x0", "x1", d["x0"], d["x1"])
    ox, oy, k = 50, 610, 2.7
    b.append(text(ox, 592, "(c) Result of the trimming", 22, bold=True))
    b.extend(edge_map(edges, ox, oy, k))
    b.append(box(ox, oy, k, f["xmin"], f["xmax"], f["ymin"], f["ymax"], RED, "8 6"))
    b.append(box(ox, oy, k, d["x0"], d["x1"], d["y0"], d["y1"], GREEN))
    tx = 440
    b.append(text(ox + 10 * k, oy + 14 * k, "noise pixel", 18, color=RED))
    b.append(line(tx, oy + 60, tx + 40, oy + 60, RED, 3, "8 6"))
    b.append(text(tx + 52, oy + 67, "Raw box, stretched by the noise pixel", 21))
    b.append(text(tx + 52, oy + 95, "x = %d to %d, y = %d to %d" % (f["xmin"], f["xmax"], f["ymin"], f["ymax"]), 20))
    b.append(line(tx, oy + 150, tx + 40, oy + 150, GREEN, 3))
    b.append(text(tx + 52, oy + 157, "Trimmed box, used by the decision", 21))
    b.append(text(tx + 52, oy + 185, "x = %d to %d, y = %d to %d" % (d["x0"], d["x1"], d["y0"], d["y1"]), 20))
    b.append(text(tx + 52, oy + 240, "W = %d - %d + 1 = %d" % (d["x1"], d["x0"], d["w"]), 21))
    b.append(text(tx + 52, oy + 270, "H = %d - %d + 1 = %d" % (d["y1"], d["y0"], d["h"]), 21))
    save("stage2_example_trimming", 1000, 970, b)


def sampling(edges, f, d):
    b = []
    x0, x1, y0, w, h = d["x0"], d["x1"], d["y0"], d["w"], d["h"]
    ox, oy, k = 40, 52, 3.0
    b.append(text(ox, 34, "(a) Four sample positions", 22, bold=True))
    b.extend(edge_map(edges, ox, oy, k))
    b.append(box(ox, oy, k, x0, x1, y0, d["y1"], GREEN))
    rows = []
    for i, s in enumerate((4, 3, 2, 1)):
        yc = y0 + (h >> s)
        rows.append(yc)
        yy = oy + (yc + 0.5) * k
        ty = oy + 62 + i * 50
        b.append('<path d="M%g %gH%gL%g %gH%g" stroke="%s" stroke-width="2.5" fill="none"/>'
                 % (ox + x0 * k, yy, ox + 128 * k + 4, ox + 128 * k + 40, ty - 7, ox + 128 * k + 54, BLUE))
        b.append(text(ox + 128 * k + 62, ty, "%s: y0 + (H >> %d) = %d + %d = %d"
                      % (("r1", "r2", "r4", "r8")[i], s, y0, h >> s, yc), 21))
    b.append(text(ox + 128 * k + 62, oy + 290, "Trimmed box: x0 = %d, x1 = %d, y0 = %d" % (x0, x1, y0), 20))
    b.append(text(ox + 128 * k + 62, oy + 320, "W = %d, H = %d" % (w, h), 20))

    def bars(top, items, title):
        b.append(text(40, top, title, 22, bold=True))
        bx, bk = 150, 5.0
        for j, (lab, l, r, note, col) in enumerate(items):
            yy = top + 22 + j * 34
            b.append(text(40, yy + 19, lab, 20))
            b.append(rect(bx + (l - x0) * bk, yy, (r - l + 1) * bk, 24, fill=col))
            b.append(text(bx + w * bk + 22, yy + 19, note, 20))
        end = top + 22 + len(items) * 34
        for xx in (bx, bx + w * bk):
            b.append(line(xx, top + 14, xx, end, "#777777", 1.5, "6 5"))
        b.append(text(bx, end + 20, "x0 = %d" % x0, 18, "middle"))
        b.append(text(bx + w * bk, end + 20, "x1 = %d" % x1, 18, "middle"))

    yc = rows[1]
    win = [(y, max(f["rl"][y], x0), min(f["rr"][y], x1)) for y in range(yc - 2, yc + 3)]
    best = max(r - l + 1 for _, l, r in win)
    assert best == d["r2"]
    bars(488, [("row %d" % y, l, r, "%d - %d + 1 = %d%s" % (r, l, r - l + 1, " (largest: r2)" if r - l + 1 == best else ""),
                GREEN if r - l + 1 == best else "#9dc8f7") for y, l, r in win],
         "(b) Five rows around row %d; the largest width is kept" % yc)
    it = []
    for n, yc in zip(("r1", "r2", "r4", "r8"), rows):
        y = max(range(yc - 2, yc + 3), key=lambda q: g2.clamped_width(f, q, x0, x1))
        l, r = max(f["rl"][y], x0), min(f["rr"][y], x1)
        assert r - l + 1 == d[n]
        it.append(("%s = %d" % (n, d[n]), l, r, "%s / W = %.2f" % (n, d[n] / w), BLUE))
    bars(748, it, "(c) The four widths compared with W = %d" % w)
    save("stage2_example_sampling", 1000, 940, b)


def main():
    im = synthetic_image()
    raw, f, _ = g2.run(im, 3)
    code, d = g2.decide(f)
    assert code == 2                      # 010 = hinh tron
    edges = [(x, y) for x, y, e in g2.g1.valid_stream(raw) if e]
    assert len(edges) == f["n"]
    print("class", code, d, "raw box", f["xmin"], f["xmax"], f["ymin"], f["ymax"], "max", max(f["ph"]), max(f["pv"]))
    trimming(edges, f, d)
    sampling(edges, f, d)


if __name__ == "__main__":
    main()
