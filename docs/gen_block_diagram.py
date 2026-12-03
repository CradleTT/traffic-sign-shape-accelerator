#!/usr/bin/env python
"""Ve so do khoi tong the (SVG) cua hardware accelerator theo RTL hien tai.

    python docs/gen_block_diagram.py            -> docs/block_diagram.svg

Chi dung thu vien chuan. Muon co PNG: mo SVG bang trinh duyet / Inkscape roi xuat anh.
"""
import os
from xml.sax.saxutils import escape as esc

W, H = 1900, 1300
out = []


def add(s):
    out.append(s)


def box(x, y, w, h, title, lines=(), fill="#ffffff", stroke="#333", tsize=15, lsize=12.5, rx=6, bold=True,
        dash=None, title_color="#111", mono_from=None):
    d = ' stroke-dasharray="%s"' % dash if dash else ""
    add('<rect x="%d" y="%d" width="%d" height="%d" rx="%d" fill="%s" stroke="%s" stroke-width="1.6"%s/>'
        % (x, y, w, h, rx, fill, stroke, d))
    add('<text x="%d" y="%d" font-size="%s" font-weight="%s" fill="%s">%s</text>'
        % (x + 8, y + tsize + 5, tsize, "bold" if bold else "normal", title_color, esc(title)))
    yy = y + tsize + 8 + lsize + 4
    for ln in lines:
        add('<text x="%d" y="%d" font-size="%s" fill="#222">%s</text>' % (x + 10, yy, lsize, esc(ln)))
        yy += lsize + 5


def arrow(pts, label=None, lx=None, ly=None, color="#1a1a1a", width=1.6, anchor="start", lsize=12, both=False):
    p = " ".join("%d,%d" % q for q in pts)
    m = ' marker-start="url(#arrs)"' if both else ""
    add('<polyline points="%s" fill="none" stroke="%s" stroke-width="%s" marker-end="url(#arr)"%s/>'
        % (p, color, width, m))
    if label:
        add('<text x="%d" y="%d" font-size="%s" fill="%s" text-anchor="%s" font-family="Consolas, monospace">%s</text>'
            % (lx, ly, lsize, color, anchor, esc(label)))


def vtext(x, y, s, size=11, color="#222"):
    """Chu xoay doc (doc tu duoi len)."""
    add('<text x="%d" y="%d" font-size="%s" fill="%s" text-anchor="middle" font-family="Consolas, monospace" '
        'transform="rotate(-90 %d %d)">%s</text>' % (x, y, size, color, x, y, esc(s)))


def line(pts, color="#1a1a1a", width=1.6, dash=None):
    d = ' stroke-dasharray="%s"' % dash if dash else ""
    add('<polyline points="%s" fill="none" stroke="%s" stroke-width="%s"%s/>'
        % (" ".join("%d,%d" % q for q in pts), color, width, d))


def text(x, y, s, size=12, anchor="start", color="#222", mono=True, weight="normal"):
    f = ' font-family="Consolas, monospace"' if mono else ""
    add('<text x="%d" y="%d" font-size="%s" fill="%s" text-anchor="%s" font-weight="%s"%s>%s</text>'
        % (x, y, size, color, anchor, weight, f, esc(s)))


C1, C1S = "#eaf2fb", "#2f6db3"      # Stage 1
C2, C2S = "#eaf7ee", "#2e8b57"      # Stage 2
MEM = "#fff3d6"                     # khoi luu tru (BRAM / LUTRAM)
BUS = "#b03a2e"                     # bus luong edge

add('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" '
    'font-family="Arial, Helvetica, sans-serif" xml:space="preserve">' % (W, H, W, H))
add('<defs><marker id="arr" markerWidth="10" markerHeight="8" refX="9" refY="4" orient="auto">'
    '<path d="M0,0 L10,4 L0,8 z" fill="context-stroke"/></marker>'
    '<marker id="arrs" markerWidth="10" markerHeight="8" refX="1" refY="4" orient="auto">'
    '<path d="M10,0 L0,4 L10,8 z" fill="context-stroke"/></marker></defs>')
add('<rect width="100%" height="100%" fill="#ffffff"/>')
text(W // 2, 32, "Traffic Sign Shape Recognition Hardware Accelerator: overall block diagram (RTL)", 22,
     "middle", "#111", False, "bold")
text(W // 2, 54, "128 x 128 x 4-bit image, 1 pixel/clock, 0 DSP, no CPU. Bit widths for IMG_WIDTH = IMG_HEIGHT = 128.",
     13.5, "middle", "#444", False)

# ---------------- traffic_sign_top ----------------
box(110, 68, 1680, 1195, "traffic_sign_top", fill="#fbfbfb", stroke="#111", tsize=17)
# Cong vao / ra cua top
arrow([(20, 120), (110, 120)], "clk", 20, 113)
arrow([(20, 150), (110, 150)], "reset", 20, 143)
arrow([(20, 180), (110, 180)], "edge_threshold[4:0]", 14, 173, lsize=11)

# ================= STAGE 1 =================
box(140, 100, 1620, 560, "stage1_top  (Stage 1: status management + edge detection)", fill=C1, stroke=C1S,
    tsize=16, title_color=C1S)

# Master FSM
box(165, 140, 280, 300, "accelerator_fsm  (master FSM)", [
    "Status management:",
    "  IDLE -> PREFILL -> COMPUTE",
    "  -> FLUSH -> DONE (1 frame / reset)",
    "Coordinate counters (x, y):",
    "  x_cnt[6:0], y_cnt[6:0]",
    "Read address counter rd_addr[13:0]",
    "  (+1 per pixel, no y*W multiplier)",
    "pix_valid = rd_en delayed 1 clock",
    "frame_end: 1-clock pulse after",
    "  edge_last",
], stroke=C1S)

# Image BRAM
box(165, 495, 280, 140, "image_bram", [
    "16,384 x 4-bit (block RAM, 2 x RAMB36)",
    "$readmemh(INIT_FILE), raster order",
    "Synchronous read, latency 1 clock",
], fill=MEM, stroke="#b8860b", lsize=12)
arrow([(230, 440), (230, 495)], "rd_en", 238, 472)
arrow([(320, 440), (320, 495)], "rd_addr[13:0]", 328, 485)

# ---- stage1_edge_pipeline ----
box(500, 130, 1065, 505, "stage1_edge_pipeline  (approximate multiplierless convolution engine path)", fill="#f5f9ff",
    stroke=C1S, tsize=14, title_color=C1S)


def wingen(x, wlabel, depth, note):
    box(x, 175, 200, 280, "LBuffer_WinGen " + wlabel, fill="#ffffff", stroke=C1S, tsize=12.5)
    box(x + 10, 205, 180, 110, "line_buffer_pool", [
        "2 x line_buffer_ram",
        "  %s x 4-bit (LUTRAM)" % depth,
        note,
        "latency 2 clocks",
    ], fill=MEM, stroke="#b8860b", tsize=12, lsize=11)
    box(x + 10, 330, 180, 115, "window_generator_3x3", [
        "3 x 3 shift registers",
        "p00 .. p22 (4-bit each)",
        "win_valid = in_valid + 3",
    ], stroke=C1S, tsize=12, lsize=11)
    arrow([(x + 100, 315), (x + 100, 330)])


# LBuffer_WinGen #1 + bo dem (ax, ay)
wingen(515, "#1 (W = 128)", 128, "rows i-2, i-1, i aligned")
box(515, 480, 200, 145, "Coordinate counters", [
    "(ax, ay): count win_valid",
    "  (7-bit each)",
    "full-window mask:",
    "  a_full = ax>=2 && ay>=2",
    "centre = (ax-1, ay-1)",
], stroke=C1S, tsize=12, lsize=11)
arrow([(615, 455), (615, 480)], "win_valid", 621, 472, lsize=10)

# Convolution_Engine (Gaussian cross)
box(775, 175, 210, 280, "Convolution_Engine", [
    "Gaussian cross (shift-add):",
    "s = (p11 << 2) + p01",
    "    + p10 + p12 + p21",
    "g = (s + 4) >> 3  (0..15)",
    "2 pipeline stages",
    "0 multipliers",
], stroke=C1S, tsize=13, lsize=11)
arrow([(715, 260), (775, 260)])
for i, s in enumerate(("p01,p10,", "p11,p12,", "p21 [3:0]")):
    text(719, 226 + 11 * i, s, 10)
# a_full / tam -> Convolution_Engine (vao tu duoi)
arrow([(715, 560), (905, 560), (905, 455)])
text(722, 553, "a_full, centre (ax-1, ay-1)", 10)

# LBuffer_WinGen #2 + bo dem (bx, by)
wingen(1045, "#2 (W = 126)", 126, "Gaussian image 126x126")
box(1045, 480, 200, 145, "Coordinate counters", [
    "(bx, by): count win_valid",
    "  (7-bit each)",
    "full-window mask:",
    "  b_full = bx>=2 && by>=2",
    "centre = (bx, by) in image",
], stroke=C1S, tsize=12, lsize=11)
arrow([(1145, 455), (1145, 480)], "win_valid", 1151, 472, lsize=10)
arrow([(985, 260), (1045, 260)])
for i, s in enumerate(("g_pixel", "[3:0],", "g_valid")):
    text(989, 226 + 11 * i, s, 10)

# gradient_cross_engine
box(1300, 175, 245, 280, "gradient_cross_engine", [
    "d = |p12 - p10| + |p21 - p01|",
    "  (L1 gradient, 0..30, 5-bit)",
    "edge_pixel = d >= threshold",
    "  (decided T = 3)",
    "2 pipeline stages",
    "0 multipliers",
], stroke=C1S, tsize=13, lsize=11.5)
arrow([(1245, 260), (1300, 260)])
for i, s in enumerate(("p01,p10,", "p12,p21", "[3:0]")):
    text(1248, 226 + 11 * i, s, 10)
arrow([(1245, 560), (1400, 560), (1400, 455)])
text(1252, 553, "b_full, bx, by", 10)

# edge_threshold: cong vao top -> gradient_cross_engine (net dut)
line([(110, 180), (136, 180), (136, 97), (1470, 97)], "#555", 1.3, "5,3")
arrow([(1470, 97), (1470, 175)], color="#555", width=1.3)
text(1476, 165, "edge_threshold[4:0]", 10.5, color="#555")

# BRAM / FSM -> pipeline
arrow([(445, 260), (515, 260)])
text(450, 252, "pix_valid", 10.5)
arrow([(445, 560), (492, 560), (492, 320), (515, 320)])
text(450, 552, "pixel", 10.5)
text(450, 575, "[3:0]", 10.5)

# edge_last detect
box(1585, 480, 140, 145, "edge_last detect", [
    "edge_valid &&",
    "edge_x == 125 &&",
    "edge_y == 125",
], stroke=C1S, tsize=12.5, lsize=11.5)
# Luong edge ra tu gradient_cross_engine
arrow([(1545, 320), (1655, 320), (1655, 480)], color=BUS, width=2.2)
text(1550, 300, "edge_valid, edge_pixel,", 11, color=BUS)
text(1550, 314, "edge_x[6:0], edge_y[6:0]", 11, color=BUS)
# edge_last -> FSM (duong vong phia duoi, vao canh trai FSM)
line([(1655, 625), (1655, 648), (152, 648), (152, 300)])
arrow([(152, 300), (165, 300)])
text(900, 643, "edge_last (last edge pixel of the frame)", 11)

# ================= STAGE 2 =================
box(140, 690, 1620, 550, "stage2_top  (Stage 2: parallel shape recognition, one pass, no frame buffer)",
    fill=C2, stroke=C2S, tsize=16, title_color=C2S)

# Bus luong edge tu Stage 1 xuong Stage 2
line([(1655, 320), (1745, 320), (1745, 672), (180, 672), (180, 1000)], BUS, 2.6)
text(1000, 667, "edge stream: edge_valid, edge_pixel, edge_x[6:0], edge_y[6:0]  (x, y = 2..125, 124 x 124, raster)",
     12, "middle", BUS)
arrow([(180, 810), (205, 810)], color=BUS, width=2.4)
arrow([(180, 1000), (205, 1000)], color=BUS, width=2.4)

# Integral projection unit
box(205, 730, 470, 205, "integral_projection_unit  (ipu)", [
    "row counter row_cnt[7:0]  -> P_H[y] written at row end",
    "P_H[0..127] x 8-bit  (LUTRAM)",
    "P_V[0..127] x 8-bit  (LUTRAM, read-modify-write per pixel;",
    "   first valid row overwrites, so no clearing needed)",
    "max_ph, max_pv [7:0]  (comparator + register)",
    "async read ports: ph_out = P_H[rd_row], pv_out = P_V[rd_col]",
], fill="#ffffff", stroke=C2S, tsize=14, lsize=12)

# Multiplierless extent unit
box(205, 950, 470, 255, "multiplierless_extent_unit  (meu)", [
    "row latches: row_l, row_r [6:0], row_has",
    "RL[0..127], RR[0..127] x 7-bit, HAS[0..127] x 1-bit",
    "   (LUTRAM, written at row end)",
    "async read: rl_out, rr_out, has_out at rd_row",
    "global box Xmin/Xmax/Ymin/Ymax [6:0], N_pixels[14:0]",
    "   (comparators + counter; debug only, not used",
    "    by the decision tree)",
], fill="#ffffff", stroke=C2S, tsize=14, lsize=12)

# Hardware shape decision
box(850, 720, 760, 495, "hardware_shape_decision  (hsd)", fill="#ffffff", stroke=C2S, tsize=14)
box(870, 755, 230, 440, "Control FSM", [
    "S_IDLE   wait start (frame_end)",
    "S_LO     scan y0 / x0 upward",
    "S_HI     scan y1 / x1 downward",
    "S_CHECK  size + aspect",
    "S_SAMPLE 4 x 5 row reads",
    "S_DECIDE comparator chain",
    "S_DONE   hold result",
    "",
    "1 array address / clock",
    "about 38 clocks after frame_end",
    "(worst case about 272)",
    "",
    "rd_row[6:0] = y0 / y1 / y_smp",
    "rd_col[6:0] = x0 / x1",
], stroke=C2S, tsize=13, lsize=11.5)
box(1120, 755, 470, 95, "Background trimming (integral projection)", [
    "thr = max(1, max >> 3); y0, y1 = first / last row P_H >= thr_h",
    "x0, x1 = first / last column P_V >= thr_v",
    "W = x1 - x0 + 1, H = y1 - y0 + 1  (8-bit)",
], stroke=C2S, tsize=12.5, lsize=11.3)
box(1120, 860, 470, 80, "Size / aspect check", [
    "no edge, W < 16 or H < 16  -> 000 none",
    "W > (H << 1) or H > (W << 1)  -> 111 uncertain",
], stroke=C2S, tsize=12.5, lsize=11.3)
box(1120, 950, 470, 105, "Row-width sampler", [
    "rows y0 + (H >> 4), (H >> 3), (H >> 2), (H >> 1), each +-2 rows",
    "width = min(RR, x1) - max(RL, x0) + 1  (0 if no edge)",
    "r1, r2, r4, r8 = max width per sample  [7:0]",
], stroke=C2S, tsize=12.5, lsize=11.3)
box(1120, 1065, 470, 140, "Decision tree (shift-add comparators)", [
    "(r8 << 4) <  13W  -> 001 triangle",
    "(r1 << 4) >= 11W  -> 011 square / rectangle",
    "(r2 << 4) <   7W  -> 100 diamond",
    "(r4 << 4) <  14W  -> 101 octagon,  else 010 circle",
    "qW = sum of (W << b) for set bits of q (13-bit, no *)",
], stroke=C2S, tsize=12.5, lsize=11.3)
arrow([(1355, 850), (1355, 860)])
arrow([(1355, 940), (1355, 950)])
arrow([(1355, 1055), (1355, 1065)])

# ipu <-> hsd
arrow([(675, 770), (870, 770)])
text(683, 763, "max_ph, max_pv [7:0]", 11)
arrow([(675, 805), (870, 805)])
text(683, 798, "ph_out, pv_out [7:0]", 11)
arrow([(870, 845), (675, 845)])
text(683, 838, "rd_row[6:0], rd_col[6:0]", 11)
# meu <-> hsd
arrow([(675, 1020), (870, 1020)])
text(683, 1013, "rl/rr_out[6:0], has_out", 11)
arrow([(870, 1060), (675, 1060)])
text(683, 1053, "rd_row[6:0] (shared)", 11)

# frame_end: canh trai FSM -> vong trai -> day hsd (start)
PUR = "#6a1b9a"
line([(165, 420), (132, 420), (132, 1228), (985, 1228)], PUR, 1.8)
arrow([(985, 1228), (985, 1195)], color=PUR, width=1.8)
vtext(128, 820, "frame_end", 11.5, PUR)
text(700, 1223, "frame_end -> start", 11.5, color=PUR)

# acc_busy: canh trai FSM -> vong trai -> cong ra cua top (net dut)
line([(165, 380), (122, 380), (122, 1252), (1840, 1252)], "#555", 1.3, "5,3")
arrow([(1840, 1252), (1870, 1252)], color="#555", width=1.3)
vtext(118, 560, "acc_busy", 11, "#555")
text(1798, 1246, "acc_busy", 11.5, color="#555")

# Outputs
arrow([(1610, 1100), (1870, 1100)], width=2)
text(1620, 1093, "shape_class[2:0]", 12, weight="bold")
arrow([(1610, 1140), (1870, 1140)])
text(1620, 1133, "class_valid (pulse)", 11.5)
arrow([(1610, 1180), (1870, 1180)])
text(1620, 1173, "decision_done", 11.5)

# Legend
lx, ly = 1625, 735
add('<rect x="%d" y="%d" width="130" height="190" fill="#ffffff" stroke="#999"/>' % (lx, ly))
text(lx + 8, ly + 18, "Legend", 12.5, mono=False, weight="bold")
add('<rect x="%d" y="%d" width="22" height="14" fill="%s" stroke="#b8860b"/>' % (lx + 8, ly + 30, MEM))
text(lx + 36, ly + 42, "memory", 11.5, mono=False)
add('<rect x="%d" y="%d" width="22" height="14" fill="#ffffff" stroke="%s"/>' % (lx + 8, ly + 52, C2S))
text(lx + 36, ly + 64, "logic", 11.5, mono=False)
add('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="%s" stroke-width="2.6"/>' % (lx + 8, ly + 86, lx + 30, ly + 86, BUS))
text(lx + 36, ly + 90, "edge stream", 11.5, mono=False)
add('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="#6a1b9a" stroke-width="2"/>' % (lx + 8, ly + 108, lx + 30, ly + 108))
text(lx + 36, ly + 112, "control", 11.5, mono=False)
add('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="#555" stroke-dasharray="5,3"/>' % (lx + 8, ly + 130, lx + 30, ly + 130))
text(lx + 36, ly + 134, "config/status", 11.5, mono=False)
text(lx + 8, ly + 158, "Codes 110: reserved", 11, mono=False)
text(lx + 8, ly + 176, "Async active-high reset", 11, mono=False)

add("</svg>")

path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "block_diagram.svg")
with open(path, "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(out))
print("wrote", path)
