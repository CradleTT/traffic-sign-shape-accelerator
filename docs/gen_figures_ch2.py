#!/usr/bin/env python
"""Ve cac hinh Chuong 2 (co so ly thuyet, Figure 2.1 .. 2.11) cho bao cao.

    python docs/gen_figures_ch2.py        -> docs/figures/fig2_*.svg

Hinh ve tu dau (khong chep tu tai lieu tham khao). Figure 2.4 va 2.5 dung Test.hex va golden model
(golden_model/stage1_golden.py, stage2_golden.py); Figure 2.2 dung mot anh bien bao tong hop 8-bit.
Chi dung thu vien chuan.
"""
import base64
import math
import os
import struct
import sys
import zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from gen_figures import (Svg, ROOT, C1, C1S, C2, C2S, CTL, CTLS, MEM, MEMS, REG, REGS, BUS, GRY,  # noqa: E402
                         ideal_width)

sys.path.insert(0, os.path.join(ROOT, "golden_model"))
import stage1_golden as g1  # noqa: E402

RED, BLUE, YEL = "#c62828", "#1565c0", "#f9a825"


def png8(img):
    """PNG xam 8-bit (gia tri 0..255) dang data URI."""
    h, w = len(img), len(img[0])
    raw = b"".join(b"\x00" + bytes(row) for row in img)

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    data = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 0, 0, 0, 0)) +
            chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))
    return "data:image/png;base64," + base64.b64encode(data).decode("ascii")


def image(s, x, y, size, img8):
    s.add('<image x="%d" y="%d" width="%d" height="%d" style="image-rendering:pixelated" '
          'preserveAspectRatio="none" href="%s"/>' % (x, y, size, size, png8(img8)))
    s.rect(x, y, size, size, "none", "#333", 1, 0)


# ======================================================================
# Figure 2.1: nam lop hinh dang bien bao (ve bieu tuong, khong chep anh)
# ======================================================================
def fig_sign_classes():
    s = Svg(1140, 330)
    items = [("Triangle", "warning signs", "001"), ("Circle", "prohibition / mandatory", "010"),
             ("Square / rectangle", "information signs", "011"), ("Diamond", "priority road", "100"),
             ("Octagon", "stop", "101")]
    for i, (name, use, code) in enumerate(items):
        cx, cy = 130 + i * 220, 130
        if i == 0:
            s.add('<polygon points="%s,%s %s,%s %s,%s" fill="#fff" stroke="%s" stroke-width="12" '
                  'stroke-linejoin="round"/>' % (cx, cy - 80, cx + 90, cy + 75, cx - 90, cy + 75, RED))
            s.text(cx, cy + 50, "!", 70, "middle", "#111", False, "bold")
        elif i == 1:
            s.add('<circle cx="%s" cy="%s" r="82" fill="#fff" stroke="%s" stroke-width="14"/>' % (cx, cy, RED))
            s.add('<line x1="%s" y1="%s" x2="%s" y2="%s" stroke="#111" stroke-width="10"/>'
                  % (cx - 45, cy + 45, cx + 45, cy - 45))
        elif i == 2:
            s.rect(cx - 80, cy - 80, 160, 160, BLUE, "#0d47a1", 4, 8)
            s.rect(cx - 25, cy - 50, 50, 100, "#fff", "#fff", 1, 2)
        elif i == 3:
            s.add('<polygon points="%s,%s %s,%s %s,%s %s,%s" fill="#fff" stroke="#333" stroke-width="3"/>'
                  % (cx, cy - 90, cx + 90, cy, cx, cy + 90, cx - 90, cy))
            s.add('<polygon points="%s,%s %s,%s %s,%s %s,%s" fill="%s"/>'
                  % (cx, cy - 62, cx + 62, cy, cx, cy + 62, cx - 62, cy, YEL))
        else:
            r = 85
            pts = " ".join("%.1f,%.1f" % (cx + r * math.cos(math.radians(22.5 + 45 * k)),
                                          cy + r * math.sin(math.radians(22.5 + 45 * k))) for k in range(8))
            s.add('<polygon points="%s" fill="%s" stroke="#fff" stroke-width="5"/>' % (pts, RED))
            s.add('<polygon points="%s" fill="none" stroke="%s" stroke-width="2"/>' % (pts, RED))
            s.text(cx, cy + 12, "STOP", 34, "middle", "#fff", False, "bold")
        s.text(cx, 255, name, 16, "middle", "#111", False, "bold")
        s.text(cx, 278, use, 12.5, "middle", "#444", False)
        s.text(cx, 302, "shape_class = " + code, 12, "middle", C2S)
    s.save("fig2_01_sign_classes")


# ======================================================================
# Figure 2.2: anh 8-bit va 4-bit (anh tong hop)
# ======================================================================
def synth_sign(n=128):
    """Bien bao tron tong hop, nen co do doc sang toi (8-bit)."""
    img = []
    for y in range(n):
        row = []
        for x in range(n):
            bg = 70 + int(110 * x / (n - 1)) + int(30 * math.sin(y / 9.0))
            r = math.hypot(x - 64, y - 62)
            v = bg
            if r < 50:
                v = 230 - int(40 * r / 50)            # long trang co bong
            if 40 <= r < 50:
                v = 95 - int(25 * (r - 40) / 10)       # vien do (xam toi)
            if r < 40 and abs((x - 64) + (y - 62)) < 7 and abs((x - 64) - (y - 62)) < 52:
                v = 40                                  # vach cheo
            row.append(max(0, min(255, v)))
        img.append(row)
    return img


def fig_bit_depth():
    s = Svg(980, 470)
    a = synth_sign()
    q = [[(v >> 4) * 17 for v in row] for row in a]
    image(s, 60, 30, 300, a)
    image(s, 420, 30, 300, q)
    s.text(210, 360, "8-bit: 256 gray levels", 14, "middle", "#111", False, "bold")
    s.text(570, 360, "4-bit: 16 gray levels (value >> 4)", 14, "middle", "#111", False, "bold")
    # thang xam
    for k in range(16):
        s.rect(780, 30 + k * 18.75, 40, 18.75, "#%02x%02x%02x" % ((k * 17,) * 3), "#999", 0.5, 0)
        s.text(830, 45 + k * 18.75, str(k), 11)
    s.text(800, 360, "levels 0 .. 15", 12, "middle", "#333", False)
    s.note(60, 410, ["Synthetic 128 x 128 sign image. The 4-bit image shows visible bands in the smooth shading, "
                     "but the outline of the sign, which carries the shape, is unchanged."], 12)
    s.save("fig2_02_bit_depth")


# ======================================================================
# Figure 2.3: loc khong gian voi kernel 3x3
# ======================================================================
def grid(s, x0, y0, n, m, c, vals=None, hl=None, fill="#fff"):
    for yy in range(n):
        for xx in range(m):
            f = fill
            if hl and hl[0] <= xx < hl[0] + 3 and hl[1] <= yy < hl[1] + 3:
                f = "#d7e7f8"
            s.rect(x0 + xx * c, y0 + yy * c, c, c, f, "#888", 1, 0)
            if vals:
                s.text(x0 + xx * c + c / 2, y0 + yy * c + c / 2 + 5, vals[yy][xx], 13, "middle")


def fig_spatial_filter():
    s = Svg(1060, 420)
    c = 40
    vals = [[str((3 * x + 5 * y) % 10) for x in range(7)] for y in range(7)]
    grid(s, 40, 50, 7, 7, c, vals, hl=(2, 2))
    s.rect(40 + 2 * c, 50 + 2 * c, 3 * c, 3 * c, "none", C1S, 3, 0)
    s.text(180, 40, "input image f(x, y)", 14, "middle", "#111", False, "bold")
    kv = [["w(-1,-1)", "w(0,-1)", "w(1,-1)"], ["w(-1,0)", "w(0,0)", "w(1,0)"], ["w(-1,1)", "w(0,1)", "w(1,1)"]]
    for yy in range(3):
        for xx in range(3):
            s.rect(420 + xx * 70, 120 + yy * 50, 70, 50, "#fff3d6", MEMS, 1.2, 0)
            s.text(455 + xx * 70, 150 + yy * 50, kv[yy][xx], 11.5, "middle")
    s.text(525, 108, "3 x 3 kernel w", 14, "middle", "#111", False, "bold")
    s.arrow([(40 + 7 * c + 4, 195), (415, 195)], color=C1S, sw=2)
    s.text(530, 300, "multiply, add the 9 products", 12, "middle", "#333", False)
    s.text(530, 320, "g(x, y) = sum w(i, j) f(x+i, y+j)", 12, "middle", "#111")
    s.arrow([(632, 195), (735, 195)], color=C1S, sw=2)
    grid(s, 760, 90, 5, 5, c, hl=None)
    s.rect(760 + 1 * c, 90 + 1 * c, c, c, "#d7e7f8", C1S, 3, 0)
    s.text(860, 80, "output image g(x, y)", 14, "middle", "#111", False, "bold")
    s.text(860, 310, "cropping: 7 x 7 -> 5 x 5", 12, "middle", "#333", False)
    s.note(40, 390, ["The window moves one pixel at a time in raster order; each position gives one output pixel. "
                     "Without padding, each 3 x 3 stage removes one pixel on every side."], 12)
    s.save("fig2_03_spatial_filter")


# ======================================================================
# Figure 2.4, 2.5: phat hien bien va phep chieu (Test.hex, golden model)
# ======================================================================
def test_edges():
    img = g1.load_hex(os.path.join(ROOT, "Test.hex"))
    g = g1.gaussian_cross(img)
    d = g1.gradient_cross(g)
    e = g1.threshold(d, 3)
    z = lambda m: [[v or 0 for v in r] for r in m]      # None (ngoai vung 124 x 124) -> 0
    return img, z(d), z(e)


def pad_to(m, n=128, v=0):
    """Dat ma tran nho vao giua khung n x n (de 3 anh cung toa do)."""
    h, w = len(m), len(m[0])
    oy, ox = (n - h) // 2, (n - w) // 2
    out = [[v] * n for _ in range(n)]
    for y in range(h):
        for x in range(w):
            out[oy + y][ox + x] = m[y][x]
    return out


def fig_edge_detection():
    img, d, e = test_edges()
    s = Svg(1060, 420)
    mx = max(max(r) for r in d) or 1
    ims = [[[v * 17 for v in r] for r in img],
           [[min(255, v * 255 // mx) for v in r] for r in d],
           [[255 if v else 0 for v in r] for r in e]]
    labels = ["(a) 4-bit grayscale image", "(b) gradient magnitude |dx| + |dy|", "(c) binary edge image, T = 3"]
    for i, (im, lab) in enumerate(zip(ims, labels)):
        image(s, 40 + i * 340, 30, 300, im)
        s.text(190 + i * 340, 360, lab, 13.5, "middle", "#111", False, "bold")
    s.note(40, 395, ["Test.hex (128 x 128) processed by the bit-accurate golden model: Gaussian cross smoothing, "
                     "gradient cross, threshold."], 12)
    s.save("fig2_04_edge_detection")


def fig_projections():
    _, _, e = test_edges()
    n = len(e)
    ph = [sum(r) for r in e]
    pv = [sum(e[y][x] for y in range(n)) for x in range(n)]
    k = 2.6
    s = Svg(780, 640)
    X0, Y0 = 40, 30
    image(s, X0, Y0, int(n * k), [[255 if v else 0 for v in r] for r in e])
    PX = X0 + n * k + 15
    sc = 150.0 / max(ph)
    s.add('<g shape-rendering="crispEdges">')
    for y, v in enumerate(ph):
        if v:
            s.add('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s"/>' % (PX, Y0 + y * k, v * sc, k, C2S))
    PY = Y0 + n * k + 15
    sv = 150.0 / max(pv)
    for x, v in enumerate(pv):
        if v:
            s.add('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s"/>' % (X0 + x * k, PY, k, v * sv, C1S))
    s.add('</g>')
    s.line([(PX, Y0), (PX, Y0 + n * k)], "#333", 1)
    s.line([(X0, PY), (X0 + n * k, PY)], "#333", 1)
    s.text(PX + 10, Y0 + n * k + 12, "P_H[y] = edge pixels in row y", 12.5, mono=False, weight="bold", color=C2S)
    s.text(X0, PY + 175, "P_V[x] = edge pixels in column x", 12.5, mono=False, weight="bold", color=C1S)
    s.note(PX + 10, PY + 40, ["Edge image of Test.hex (T = 3).", "Rows and columns that cross", "the sign form the peaks;",
                              "empty rows and columns are 0."], 12)
    s.save("fig2_05_projections")


# ======================================================================
# Figure 2.6: profile do rong ly tuong
# ======================================================================
def fig_width_profiles_ch2():
    s = Svg(820, 500)
    X0, Y0, W, H = 80, 40, 520, 380

    def px(t):
        return X0 + t * W

    def py(v):
        return Y0 + H - v * H
    for k in range(6):
        v = k / 5.0
        s.line([(X0, py(v)), (X0 + W, py(v))], "#e0e0e0", 1)
        s.text(X0 - 8, py(v) + 4, "%.1f" % v, 11, "end")
    for k in range(11):
        s.line([(px(k / 10.0), Y0), (px(k / 10.0), Y0 + H)], "#e0e0e0", 1)
    s.rect(X0, Y0, W, H, "none", "#333", 1.2, 0)
    cols = {"triangle": RED, "square": BLUE, "diamond": YEL, "circle": C2S, "octagon": CTLS}
    for name, col in cols.items():
        pts = [(px(i / 200.0), py(ideal_width(name, i / 200.0))) for i in range(201)]
        s.line(pts, col, 2.5)
    for k in range(6):
        s.text(px(k / 5.0), Y0 + H + 18, "%.1f" % (k / 5.0), 11, "middle")
    s.text(X0 + W / 2, Y0 + H + 42, "relative height t from the top of the object", 12.5, "middle", "#111", False)
    s.add('<text x="25" y="%s" font-size="12.5" text-anchor="middle" transform="rotate(-90 25 %s)">'
          'relative width r(t) = width / W</text>' % (Y0 + H / 2, Y0 + H / 2))
    for i, (name, col) in enumerate(cols.items()):
        s.line([(625, 70 + i * 26), (655, 70 + i * 26)], col, 3)
        s.text(663, 75 + i * 26, name, 13, mono=False)
    s.save("fig2_06_width_profiles")


# ======================================================================
# Figure 2.7: kien truc FPGA don gian
# ======================================================================
def fig_fpga():
    s = Svg(900, 520)
    s.rect(40, 30, 700, 450, "#fafafa", "#333", 2, 6)
    for i in range(9):
        s.rect(60 + i * 74, 40, 60, 16, "#ddd", "#666", 1, 2)
        s.rect(60 + i * 74, 454, 60, 16, "#ddd", "#666", 1, 2)
    cols = ["clb", "clb", "bram", "clb", "clb", "dsp", "clb", "clb"]
    for c, kind in enumerate(cols):
        x = 80 + c * 80
        for r in range(6):
            y = 75 + r * 62
            if kind == "clb":
                s.rect(x, y, 50, 42, C1, C1S, 1.3, 3)
                s.text(x + 25, y + 26, "CLB", 10.5, "middle", C1S, False, "bold")
            elif kind == "bram" and r % 2 == 0:
                s.rect(x, y, 50, 104, MEM, MEMS, 1.3, 3)
                s.text(x + 25, y + 56, "BRAM", 10.5, "middle", MEMS, False, "bold")
            elif kind == "dsp" and r % 2 == 0:
                s.rect(x, y, 50, 104, CTL, CTLS, 1.3, 3)
                s.text(x + 25, y + 56, "DSP", 10.5, "middle", CTLS, False, "bold")
    for r in range(7):
        s.line([(60, 66 + r * 62), (720, 66 + r * 62)], "#bbb", 1, "3,3")
    for c in range(9):
        s.line([(70 + c * 80, 62), (70 + c * 80, 446)], "#bbb", 1, "3,3")
    s.note(760, 70, ["CLB: LUTs + flip-flops", "(logic, small LUTRAM,", "shift registers)", "",
                     "BRAM: 36 Kb block", "memory", "", "DSP: hard multiplier /", "accumulator (DSP48E1)", "",
                     "grey: I/O blocks", "dashed: programmable", "routing"], 12)
    s.save("fig2_07_fpga_architecture")


# ======================================================================
# Figure 2.8: quy trinh thiet ke FPGA voi golden model
# ======================================================================
def fig_design_flow_ch2():
    s = Svg(1000, 360)
    steps = [("Specification", "", "#f2f2f2", "#555"), ("Python golden model", "bit-accurate", CTL, CTLS),
             ("RTL design", "Verilog", C1, C1S), ("Behavioral simulation", "testbench vs golden", C2, C2S),
             ("Synthesis", "netlist", MEM, MEMS), ("Implementation", "place and route", MEM, MEMS),
             ("Bitstream", "program device", MEM, MEMS)]
    pos = [(30, 60), (290, 60), (550, 60), (550, 200), (290, 200), (30, 200), (30, 300)]
    pos = [(30, 60), (270, 60), (510, 60), (750, 60), (750, 200), (510, 200), (270, 200)]
    for (t, sub, f, st), (x, y) in zip(steps, pos):
        s.rect(x, y, 200, 70, f, st, 1.6, 6)
        s.text(x + 100, y + 32, t, 14, "middle", "#111", False, "bold")
        if sub:
            s.text(x + 100, y + 52, sub, 11.5, "middle", "#444", False)
    for a, b in [(0, 1), (1, 2), (2, 3)]:
        s.arrow([(pos[a][0] + 200, 95), (pos[b][0] - 2, 95)])
    s.arrow([(850, 130), (850, 198)])
    s.arrow([(750, 235), (712, 235)])
    s.arrow([(510, 235), (472, 235)])
    s.arrow([(370, 60), (370, 40), (850, 40), (850, 58)], "expected outputs", 520, 34, size=11, color=CTLS)
    s.arrow([(850, 130), (850, 150), (610, 150), (610, 132)], "mismatch", 640, 146, size=11, color=RED)
    s.text(610, 300, "Vivado: utilisation, timing, power reports", 12, "middle", MEMS, False)
    s.save("fig2_08_design_flow")


# ======================================================================
# Figure 2.9: xu ly pipeline luong pixel
# ======================================================================
def fig_pipeline():
    s = Svg(980, 360)
    stages = ["Stage 1", "Stage 2", "Stage 3"]
    cw, rh, X0, Y0 = 90, 50, 140, 60
    for c in range(8):
        s.text(X0 + c * cw + cw / 2, Y0 - 12, "clk %d" % (c + 1), 12, "middle", GRY)
    cols = [C1, C2, MEM, CTL, "#fde0dc", "#e0f2f1", "#fff9c4", "#ede7f6"]
    for r, st in enumerate(stages):
        s.text(X0 - 15, Y0 + r * rh + 30, st, 13, "end", "#111", False, "bold")
        for c in range(8):
            p = c - r
            f = cols[p % len(cols)] if 0 <= p < 6 else "#fff"
            s.rect(X0 + c * cw, Y0 + r * rh, cw, rh, f, "#999", 1, 0)
            if 0 <= p < 6:
                s.text(X0 + c * cw + cw / 2, Y0 + r * rh + 30, "pixel %d" % p, 11.5, "middle")
    s.arrow([(X0, 245), (X0 + 3 * cw - 2, 245)], color=RED)
    s.arrow([(X0 + 3 * cw, 245), (X0 + 2, 245)], color=RED)
    s.text(X0 + 1.5 * cw, 265, "latency = 3 clocks", 12, "middle", RED, False)
    s.arrow([(X0 + 3 * cw, 290), (X0 + 4 * cw - 2, 290)], color=C2S)
    s.text(X0 + 3.5 * cw, 310, "1 pixel / clock", 12, "middle", C2S, False)
    s.note(40, 340, ["Each stage is separated by registers; a new pixel enters every clock, with valid, x and y "
                     "carried along with the data."], 12)
    s.save("fig2_09_pipeline")


# ======================================================================
# Figure 2.10: line buffer va cua so 3x3
# ======================================================================
def fig_line_buffers():
    s = Svg(1000, 390)
    s.arrow([(20, 300), (88, 300)], "pixel in (row y)", 20, 292, size=11.5)
    s.rect(90, 200, 300, 40, MEM, MEMS, 1.5, 3)
    s.text(240, 225, "line buffer 1 (row y - 1, W pixels)", 12, "middle", MEMS, False, "bold")
    s.rect(90, 100, 300, 40, MEM, MEMS, 1.5, 3)
    s.text(240, 125, "line buffer 0 (row y - 2, W pixels)", 12, "middle", MEMS, False, "bold")
    s.dot(70, 300)
    s.line([(70, 300), (70, 220), (90, 220)])
    s.arrow([(390, 220), (410, 220), (410, 170), (60, 170), (60, 120), (88, 120)], color="#555")
    rows = [("row y - 2", 120, (390, 120)), ("row y - 1", 220, (410, 220)), ("row y", 300, (88, 300))]
    c = 56
    for r, (lab, y, src) in enumerate(rows):
        s.arrow([(src[0], y), (src[0] + 20 if r != 2 else 430, y), (500, y)] if r != 2 else [(88, 300), (500, 300)])
        for k in range(3):
            s.reg(510 + k * (c + 20), y - 20, c, 40, "x%s" % ("", "-1", "-2")[k], None)
            if k < 2:
                s.arrow([(510 + k * (c + 20) + c, y), (510 + (k + 1) * (c + 20) - 2, y)])
    s.rect(495, 80, 245, 260, "none", C1S, 2, 6, "6,4")
    s.text(617, 72, "3 x 3 shift register window", 13, "middle", C1S, False, "bold")
    s.text(617, 360, "columns x, x-1, x-2 of rows y-2, y-1, y", 11, "middle", GRY, False)
    s.note(770, 120, ["Each clock: one new column", "enters on the left and the", "oldest column leaves.",
                      "", "Storage: 2 rows + 9 registers", "instead of a full frame."], 12)
    s.save("fig2_10_line_buffers")


# ======================================================================
# Figure 2.11: cau truc tong quat FSM
# ======================================================================
def fig_fsm_general():
    s = Svg(940, 330)
    s.arrow([(20, 140), (118, 140)], "inputs", 20, 132, size=12)
    s.rect(120, 100, 200, 90, C1, C1S, 1.6, 6)
    s.text(220, 140, "Next-state logic", 14, "middle", "#111", False, "bold")
    s.text(220, 162, "(combinational)", 11.5, "middle", "#444", False)
    s.reg(400, 115, 120, 60, "State register", None)
    s.arrow([(320, 145), (398, 145)], "next state", 326, 137, size=10.5)
    s.rect(580, 100, 200, 90, C2, C2S, 1.6, 6)
    s.text(680, 140, "Output logic", 14, "middle", "#111", False, "bold")
    s.text(680, 162, "(combinational)", 11.5, "middle", "#444", False)
    s.arrow([(520, 145), (578, 145)], "state", 527, 137, size=10.5)
    s.dot(550, 145)
    s.arrow([(550, 145), (550, 240), (220, 240), (220, 192)])
    s.arrow([(780, 145), (930, 145)], "outputs", 820, 137, size=12)
    s.arrow([(70, 140), (70, 60), (680, 60), (680, 98)], color=GRY, dash="5,3")
    s.text(380, 52, "Mealy only: inputs also drive the outputs", 11.5, "middle", GRY, False)
    s.text(460, 205, "clk, reset", 11, "middle", GRY)
    s.note(120, 295, ["Moore machine: outputs depend only on the state register. Registered outputs give "
                      "glitch-free control signals."], 12)
    s.save("fig2_11_fsm_structure")


FIGS = [fig_sign_classes, fig_bit_depth, fig_spatial_filter, fig_edge_detection, fig_projections,
        fig_width_profiles_ch2, fig_fpga, fig_design_flow_ch2, fig_pipeline, fig_line_buffers, fig_fsm_general]

if __name__ == "__main__":
    for fn in FIGS:
        fn()
