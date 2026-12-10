#!/usr/bin/env python
"""Ve so do khoi tong the (SVG) cua hardware accelerator theo RTL hien tai.

    python docs/gen_block_diagram.py            -> docs/block_diagram.svg

Quy uoc tren so do: moi khoi ghi "ten_instance : ten_module #(tham so)" dung nhu trong RTL,
de phan biet module (dinh nghia) va instance (ban sao duoc goi). Vi du LBuffer_WinGen la MOT module,
duoc goi HAI lan trong stage1_edge_pipeline: win_gauss (IMG_WIDTH = 128) va win_grad (IMG_WIDTH = 126).

Chi dung thu vien chuan. Muon co PNG: mo SVG bang trinh duyet / Inkscape roi xuat anh.
"""
import os
from xml.sax.saxutils import escape as esc

W, H = 2040, 1690
OX = 40   # le trai cho nhan cong vao (toan bo so do dich phai OX)
out = []


def add(s):
    out.append(s)


def box(x, y, w, h, title, lines=(), fill="#ffffff", stroke="#333", tsize=15, lsize=12.5, rx=6, bold=True,
        dash=None, title_color="#111", sub=(), sub_color=None, ssize=None, mono=False):
    """Khoi chu nhat: title (dam) + cac dong sub (mono, mau) + cac dong noi dung."""
    d = ' stroke-dasharray="%s"' % dash if dash else ""
    add('<rect x="%d" y="%d" width="%d" height="%d" rx="%d" fill="%s" stroke="%s" stroke-width="1.6"%s/>'
        % (x, y, w, h, rx, fill, stroke, d))
    add('<text x="%d" y="%d" font-size="%s" font-weight="%s" fill="%s">%s</text>'
        % (x + 8, y + tsize + 5, tsize, "bold" if bold else "normal", title_color, esc(title)))
    yy = y + tsize + 5
    ss = ssize or max(lsize - 0.5, 10.5)
    for s in sub:
        yy += ss + 4
        add('<text x="%d" y="%d" font-size="%s" fill="%s" font-family="Consolas, monospace">%s</text>'
            % (x + 8, yy, ss, sub_color or title_color, esc(s)))
    yy += 8 + lsize + 4 - (lsize + 5)
    for ln in lines:
        yy += lsize + 5
        f = ' font-family="Consolas, monospace"' if mono else ""
        add('<text x="%d" y="%d" font-size="%s" fill="#222" xml:space="preserve"%s>%s</text>' % (x + 10, yy, lsize, f, esc(ln)))


def arrow(pts, label=None, lx=None, ly=None, color="#1a1a1a", width=1.6, anchor="start", lsize=12, dash=None):
    p = " ".join("%d,%d" % q for q in pts)
    d = ' stroke-dasharray="%s"' % dash if dash else ""
    add('<polyline points="%s" fill="none" stroke="%s" stroke-width="%s" marker-end="url(#arr)"%s/>'
        % (p, color, width, d))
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
    add('<text x="%d" y="%d" font-size="%s" fill="%s" text-anchor="%s" font-weight="%s"%s xml:space="preserve">%s</text>'
        % (x, y, size, color, anchor, weight, f, esc(s)))


def dot(x, y, color="#1a1a1a", r=3.5):
    add('<circle cx="%d" cy="%d" r="%s" fill="%s"/>' % (x, y, r, color))


C1, C1S = "#eaf2fb", "#2f6db3"      # Stage 1
C2, C2S = "#eaf7ee", "#2e8b57"      # Stage 2
MEM, MEMS = "#fff3d6", "#b8860b"    # khoi luu tru (BRAM / LUTRAM)
BUS = "#b03a2e"                     # bus luong edge
PUR = "#6a1b9a"                     # dieu khien
GRY = "#555"                        # cau hinh / trang thai / debug
INST = "#7a3e00"                    # mau ten instance

add('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" '
    'font-family="Arial, Helvetica, sans-serif">' % (W, H, W, H))
add('<defs><marker id="arr" markerWidth="10" markerHeight="8" refX="9" refY="4" orient="auto">'
    '<path d="M0,0 L10,4 L0,8 z" fill="context-stroke"/></marker></defs>')
add('<rect width="100%" height="100%" fill="#ffffff"/>')
text(W // 2, 30, "Traffic Sign Shape Recognition Hardware Accelerator: overall RTL block diagram", 22,
     "middle", "#111", False, "bold")
text(W // 2, 52, "128 x 128 x 4-bit image, 1 pixel/clock, 0 DSP, no CPU. Every block is labelled "
     "instance_name : module_name #(parameters) exactly as in the RTL. Bit widths for IMG_WIDTH = IMG_HEIGHT = 128.",
     13.5, "middle", "#444", False)
add('<g transform="translate(%d,0)">' % OX)

# ---------------- traffic_sign_top ----------------
box(110, 66, 1780, 1270, "traffic_sign_top  (top module, no instance name)", fill="#fbfbfb", stroke="#111", tsize=16)
# Cong vao cua top
arrow([(-26, 122), (110, 122)], "clk", -26, 115)
arrow([(-26, 150), (110, 150)], "reset", -26, 143)
text(-26, 166, "(async, active-high)", 9.5, color=GRY)
arrow([(-26, 194), (110, 194)], "edge_threshold[4:0]", -30, 187, lsize=10.5)
text(-26, 210, "(approved value: 3)", 9.5, color=GRY)

# ================= STAGE 1 =================
box(140, 98, 1720, 595, "s1 : stage1_top", fill=C1, stroke=C1S, tsize=16, title_color=C1S)
text(300, 119, "(Stage 1: status management + approximate edge detection)", 14, color=C1S, mono=False)

# Master FSM
box(165, 140, 300, 335, "fsm : accelerator_fsm", [
    "Status management (master FSM):",
    "  IDLE -> PREFILL (rows 0-1) -> COMPUTE",
    "  -> FLUSH -> DONE (1 frame per reset)",
    "Read address counter rd_addr[13:0]",
    "  (+1 per pixel, no y*W multiplier)",
    "Coordinate counters (x, y): x_cnt, y_cnt",
    "  [6:0] = pixel being read (outputs,",
    "  not used downstream: edge_x / edge_y",
    "  come from counters in the pipeline)",
    "pix_valid = rd_en delayed 1 clock",
    "frame_end = 1-clock pulse, 1 clock",
    "  after edge_last (in FLUSH)",
    "acc_done: stage1_top output, unused",
], sub=("master FSM, 1 instance",), sub_color=INST, stroke=C1S, tsize=14, lsize=11.5)

# Image BRAM
box(165, 520, 300, 150, "bram : image_bram", [
    "16,384 x 4-bit, $readmemh(INIT_FILE),",
    "  raster order (addr = y*128 + x by counting)",
    "Synchronous read, latency 1 clock",
    "Inferred block RAM (expected 2 x RAMB36;",
    "  Vivado synthesis not run yet)",
], sub=("#(DEPTH = 16384)",), sub_color=INST, fill=MEM, stroke=MEMS, tsize=14, lsize=11.3)
arrow([(235, 475), (235, 520)], "rd_en", 242, 500, lsize=11)
arrow([(345, 475), (345, 520)], "rd_addr[13:0]", 352, 500, lsize=11)

# ---- stage1_edge_pipeline ----
box(505, 132, 1155, 545, "edges : stage1_edge_pipeline", fill="#f5f9ff", stroke=C1S, tsize=14, title_color=C1S)
text(750, 151, "(approximate multiplierless convolution engine path: Gaussian cross -> gradient cross -> threshold)",
     12.5, color=C1S, mono=False)


def wingen(x, inst, param, nth, depth, note):
    box(x, 172, 240, 305, inst + " : LBuffer_WinGen", fill="#ffffff", stroke=C1S, tsize=13,
        sub=("#(IMG_WIDTH = %d)" % param, "instance %s of 2 (same module)" % nth), sub_color=INST, ssize=11)
    box(x + 10, 238, 220, 122, "line_buffer_pool : line_buffer_pool", [
        "lb1_inst, lb0_inst : line_buffer_ram",
        "  2 x (%d x 4-bit), #(DEPTH = %d)" % (depth, depth),
        "  inferred RAM (LUTRAM or SRL)",
        note,
        "latency 2 clocks",
    ], fill=MEM, stroke=MEMS, tsize=11, lsize=10.8)
    box(x + 10, 372, 220, 95, "window_generator_3x3 :", [
        "3 x 3 shift register grid, p00 .. p22 [3:0]",
        "win_valid = in_valid delayed 3 (in wrapper)",
    ], sub=("  window_generator_3x3",), sub_color="#111", stroke=C1S, tsize=11, lsize=10.6, ssize=11)
    arrow([(x + 120, 360), (x + 120, 372)])


# win_gauss + bo dem (ax, ay)
wingen(520, "win_gauss", 128, 1, 128, "rows i-2, i-1, i aligned per column")
box(520, 497, 240, 165, "Coordinate counters (ax, ay)", [
    "logic inside stage1_edge_pipeline",
    "count a_valid, wrap at 127 (7-bit each)",
    "full-window mask:",
    "  a_full = a_valid && ax >= 2 && ay >= 2",
    "window centre = (ax-1, ay-1)",
    "  -> Gaussian valid at x, y = 1 .. 126",
], stroke=C1S, tsize=12, lsize=10.8)
arrow([(640, 477), (640, 497)])
text(646, 490, "a_valid (win_valid)", 10)

# gauss : Convolution_Engine (Gaussian cross)
box(805, 172, 225, 305, "gauss : Convolution_Engine", [
    "Gaussian cross, shift-add only:",
    "  s = (p11 << 2) + p01",
    "      + p10 + p12 + p21",
    "  g = (s + 4) >> 3  (0 .. 15)",
    "  max (120+4)>>3 = 15:",
    "  no saturation needed",
    "uses 5 of 9 window pixels",
    "2 pipeline stages, 0 multipliers",
    "out_x/out_y (g_x, g_y) pass",
    "  through, unused downstream",
], sub=("#(DATA_WIDTH = 4)",), sub_color=INST, stroke=C1S, tsize=12.5, lsize=11)
arrow([(760, 265), (805, 265)])
for i, s in enumerate(("p01,p10,", "p11,p12,", "p21")):
    text(763, 232 + 11 * i, s, 9.5)
# a_full / tam -> gauss (vao tu duoi)
arrow([(760, 600), (917, 600), (917, 477)])
text(766, 593, "a_full, (ax-1, ay-1)", 10)

# win_grad + bo dem (bx, by)
wingen(1085, "win_grad", 126, 2, 126, "input = Gaussian image 126 x 126")
box(1085, 497, 240, 165, "Coordinate counters (bx, by)", [
    "logic inside stage1_edge_pipeline",
    "count b_valid, wrap at 125 (7-bit each)",
    "full-window mask:",
    "  b_full = b_valid && bx >= 2 && by >= 2",
    "centre in Gaussian image (bx-1, by-1)",
    "  = (bx, by) in the original image",
], stroke=C1S, tsize=12, lsize=10.8)
arrow([(1205, 477), (1205, 497)])
text(1211, 490, "b_valid (win_valid)", 10)
arrow([(1030, 265), (1085, 265)])
for i, s in enumerate(("g_valid,", "g_pixel", "[3:0]")):
    text(1034, 232 + 11 * i, s, 9.5)

# grad : gradient_cross_engine
box(1370, 172, 270, 305, "grad : gradient_cross_engine", [
    "d = |p12 - p10| + |p21 - p01|",
    "  (L1 gradient, 0 .. 30, 5-bit)",
    "  |a-b| by compare + subtract",
    "edge_pixel = (d >= edge_threshold)",
    "  1-bit, threshold port 0 .. 31",
    "2 pipeline stages, 0 multipliers",
    "grad_mag[4:0] = d (debug output,",
    "  not used by Stage 2)",
], sub=("#(DATA_WIDTH = 4)",), sub_color=INST, stroke=C1S, tsize=12.5, lsize=11)
arrow([(1325, 265), (1370, 265)])
for i, s in enumerate(("p01,p10,", "p12,p21", "[3:0]")):
    text(1328, 232 + 11 * i, s, 9.5)
arrow([(1325, 600), (1505, 600), (1505, 477)])
text(1331, 593, "b_full, (bx, by)", 10)

# edge_threshold: cong vao top -> grad (net dut)
line([(110, 194), (128, 194), (128, 93), (1600, 93)], GRY, 1.3, "5,3")
arrow([(1600, 93), (1600, 172)], color=GRY, width=1.3, dash="5,3")
text(1606, 165, "edge_threshold[4:0]", 10.5, color=GRY)

# BRAM / FSM -> pipeline
arrow([(465, 265), (520, 265)])
text(469, 257, "pix_valid", 10.5)
arrow([(465, 600), (490, 600), (490, 320), (520, 320)])
text(469, 592, "pixel", 10.5)
text(469, 615, "[3:0]", 10.5)

# edge_last detect (logic trong stage1_top)
box(1680, 497, 165, 165, "edge_last detect", [
    "logic in stage1_top:",
    "edge_valid &&",
    "edge_x == 125 &&",
    "edge_y == 125",
    "(last edge pixel)",
], stroke=C1S, tsize=12.5, lsize=11.3)
# Luong edge ra tu grad
arrow([(1640, 330), (1762, 330), (1762, 497)], color=BUS, width=2.2)
dot(1762, 330, BUS)
text(1650, 301, "edge_valid, edge_pixel,", 10.5, color=BUS)
text(1650, 315, "edge_x[6:0], edge_y[6:0]", 10.5, color=BUS)
# edge_last -> FSM (duong vong phia duoi, vao canh trai FSM)
line([(1762, 662), (1762, 684), (152, 684), (152, 300)])
arrow([(152, 300), (165, 300)])
text(1000, 680, "edge_last", 11)

# ================= STAGE 2 =================
box(140, 733, 1720, 580, "s2 : stage2_top", fill=C2, stroke=C2S, tsize=16, title_color=C2S)
text(300, 754, "(Stage 2: parallel shape recognition, one pass over the edge stream, no frame buffer)", 14,
     color=C2S, mono=False)

# Bus luong edge tu Stage 1 xuong Stage 2
line([(1762, 330), (1875, 330), (1875, 712), (180, 712), (180, 1080)], BUS, 2.6)
text(1010, 707, "edge stream: edge_valid, edge_pixel, edge_x[6:0], edge_y[6:0]   "
     "(x, y = 2 .. 125, 124 x 124 = 15,376 pixels/frame, raster order)", 12, "middle", BUS)
arrow([(180, 870), (205, 870)], color=BUS, width=2.4)
dot(180, 870, BUS)
arrow([(180, 1080), (205, 1080)], color=BUS, width=2.4)

# Integral projection unit
box(205, 775, 500, 225, "ipu : integral_projection_unit", [
    "row_cnt[7:0]: edges in current row; P_H[y] written at x = 125",
    "P_H[0..127] x 8-bit (LUTRAM; rows 2 .. 125 used)",
    "P_V[0..127] x 8-bit (LUTRAM, read-add-write per pixel;",
    "   row y = 2 overwrites, so no clearing needed)",
    "max_ph, max_pv [7:0]: running maximum (comparators)",
    "async read: ph_out = P_H[rd_row], pv_out = P_V[rd_col]",
    "adders + comparators only, 0 DSP",
], sub=("#(CNT_WIDTH = 8)",), sub_color=INST, fill="#ffffff", stroke=C2S, tsize=14, lsize=11.8)

# Multiplierless extent unit
box(205, 1020, 500, 270, "meu : multiplierless_extent_unit", [
    "row latches row_l, row_r [6:0], row_has",
    "RL[0..127], RR[0..127] x 7-bit, HAS[0..127] x 1-bit",
    "   (LUTRAM, written at x = 125: first / last edge x of row y)",
    "async read: rl_out, rr_out, has_out = RL/RR/HAS[rd_row]",
    "global box x_min, x_max, y_min, y_max [6:0]",
    "   and n_pixels[14:0] (comparators + counter):",
    "   outputs left unconnected in stage2_top (debug only,",
    "   not used by the decision tree; a flattening synthesis",
    "   such as the Vivado default can remove them)",
    "comparators + counters only, 0 DSP",
], fill="#ffffff", stroke=C2S, tsize=14, lsize=11.8)

# Hardware shape decision
box(880, 765, 790, 530, "hsd : hardware_shape_decision", fill="#ffffff", stroke=C2S, tsize=14)
text(1130, 784, "#(TRIM_SHIFT = 3, MIN_SIZE = 16, Q_MID = 13, Q_TOP = 11, Q_DIA = 7, Q_OCT = 14)", 11, color=INST)
box(898, 800, 245, 478, "Control FSM (inside hsd)", [
    "S_IDLE   wait start = frame_end;",
    "         max_ph == 0 -> 000 none",
    "S_LO     y0, x0 count up from 2",
    "         (first row / column >= thr)",
    "S_HI     y1, x1 count down from 125",
    "         (last row / column >= thr)",
    "S_CHECK  size + aspect test",
    "S_SAMPLE 4 sample rows x 5 reads",
    "S_DECIDE comparator chain",
    "S_DONE   hold result until reset",
    "",
    "one array address per clock",
    "rows and columns scanned together",
    "rd_row[6:0] = y0 / y1 / y_smp",
    "rd_col[6:0] = x0 / x1",
    "",
    "frame_end -> class_valid:",
    "  25 .. 71 clocks (mean 39) on",
    "  the 40-image set; simulated",
    "  upper bound 250 clocks",
], stroke=C2S, tsize=12.5, lsize=10.5, mono=True)
box(1160, 800, 490, 92, "1. Background trimming (integral projection)", [
    "thr_h = max(1, max_ph >> 3), thr_v = max(1, max_pv >> 3)",
    "y0 / y1 = first / last row with P_H >= thr_h; x0 / x1 same with P_V",
    "W = x1 - x0 + 1, H = y1 - y0 + 1  [7:0]",
], stroke=C2S, tsize=12.5, lsize=11.2)
box(1160, 902, 490, 76, "2. Size / aspect check", [
    "W < 16 or H < 16                     -> 000 none",
    "W > (H << 1) or H > (W << 1)         -> 111 uncertain",
], stroke=C2S, tsize=12.5, lsize=11, mono=True)
box(1160, 988, 490, 112, "3. Row-width sampler (reads RL / RR / HAS)", [
    "centre rows yc = y0 + (H >> 4), (H >> 3), (H >> 2), (H >> 1)",
    "each yc - 2 .. yc + 2, clamped to [y0, y1] (5 reads)",
    "width = min(RR, x1) - max(RL, x0) + 1  (0 if no edge)",
    "r1, r2, r4, r8 [7:0] = max width of each group of 5",
], stroke=C2S, tsize=12.5, lsize=11.2)
box(1160, 1110, 490, 168, "4. Decision tree (first true condition wins)", [
    "(r8 << 4) <  13W  (r8/W < 13/16)   -> 001 triangle",
    "(r1 << 4) >= 11W  (r1/W >= 11/16)  -> 011 square / rectangle",
    "(r2 << 4) <   7W  (r2/W < 7/16)    -> 100 diamond",
    "(r4 << 4) <  14W  (r4/W < 14/16)   -> 101 octagon",
    "otherwise                          -> 010 circle",
    "qW = sum of (W << b) for each set bit b of q (13-bit),",
    "  so no '*' or '/': shifts, adders, comparators only",
], stroke=C2S, tsize=12.5, lsize=11, mono=True)
arrow([(1405, 892), (1405, 902)])
arrow([(1405, 978), (1405, 988)])
arrow([(1405, 1100), (1405, 1110)])

# ipu <-> hsd
arrow([(705, 815), (898, 815)])
text(712, 808, "max_ph, max_pv [7:0]", 11)
arrow([(705, 855), (898, 855)])
text(712, 848, "ph_out, pv_out [7:0]", 11)
arrow([(898, 895), (705, 895)])
text(712, 888, "rd_row[6:0], rd_col[6:0]", 11)
# meu <-> hsd
arrow([(705, 1085), (898, 1085)])
text(712, 1078, "rl_out, rr_out[6:0], has_out", 10.5)
arrow([(898, 1125), (705, 1125)])
text(712, 1118, "rd_row[6:0] (shared)", 11)

# frame_end: canh trai FSM -> vong trai -> day hsd (start)
line([(165, 440), (132, 440), (132, 1302), (1020, 1302)], PUR, 1.8)
arrow([(1020, 1302), (1020, 1278)], color=PUR, width=1.8)
vtext(160, 1000, "frame_end (1-clock pulse)", 11.5, PUR)
text(760, 1298, "frame_end -> start", 11.5, color=PUR)

# acc_busy: canh trai FSM -> vong trai -> cong ra cua top (net dut)
line([(165, 400), (121, 400), (121, 1322), (1890, 1322)], GRY, 1.3, "5,3")
arrow([(1890, 1322), (1975, 1322)], color=GRY, width=1.3, dash="5,3")
vtext(113, 560, "acc_busy", 11, GRY)
text(1895, 1316, "acc_busy", 11.5, color=GRY)

# Outputs
arrow([(1670, 1170), (1975, 1170)], width=2.2)
text(1680, 1163, "shape_class[2:0]", 12.5, weight="bold")
arrow([(1670, 1215), (1975, 1215)])
text(1680, 1208, "class_valid (1-clock pulse)", 11.5)
arrow([(1670, 1258), (1975, 1258)])
text(1680, 1251, "decision_done (held 1)", 11.5)

# Legend
lx, ly = 1688, 768
add('<rect x="%d" y="%d" width="160" height="378" fill="#ffffff" stroke="#999"/>' % (lx, ly))
text(lx + 8, ly + 18, "Legend", 12.5, mono=False, weight="bold")
text(lx + 8, ly + 36, "inst : module", 11.5, color=INST)
text(lx + 8, ly + 51, "= instance name :", 10.5, mono=False)
text(lx + 8, ly + 64, "  module (definition)", 10.5, mono=False)
text(lx + 8, ly + 79, "#(...) = parameters", 10.5, mono=False)
add('<rect x="%d" y="%d" width="22" height="14" fill="%s" stroke="%s"/>' % (lx + 8, ly + 90, MEM, MEMS))
text(lx + 36, ly + 102, "memory", 11, mono=False)
add('<rect x="%d" y="%d" width="22" height="14" fill="#ffffff" stroke="%s"/>' % (lx + 8, ly + 110, C2S))
text(lx + 36, ly + 122, "logic", 11, mono=False)
add('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="%s" stroke-width="2.6"/>' % (lx + 8, ly + 140, lx + 30, ly + 140, BUS))
text(lx + 36, ly + 144, "edge stream", 11, mono=False)
add('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="%s" stroke-width="2"/>' % (lx + 8, ly + 160, lx + 30, ly + 160, PUR))
text(lx + 36, ly + 164, "control", 11, mono=False)
add('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="%s" stroke-dasharray="5,3"/>' % (lx + 8, ly + 180, lx + 30, ly + 180, GRY))
text(lx + 36, ly + 184, "config / status", 11, mono=False)
dot(lx + 19, ly + 200, "#1a1a1a")
text(lx + 36, ly + 204, "wire fan-out", 11, mono=False)
text(lx + 8, ly + 228, "shape_class[2:0]", 11.5, weight="bold")
for i, s in enumerate(("000 none", "001 triangle", "010 circle", "011 square / rect", "100 diamond",
                       "101 octagon", "110 reserved", "111 uncertain")):
    text(lx + 12, ly + 246 + 15 * i, s, 11)

# ================= Bang phu: phan cap module va thoi gian =================
py = 1352
box(110, py, 860, 325, "Module hierarchy (instance : module), from the RTL", fill="#ffffff", stroke="#777", tsize=14)
hier = [
    "traffic_sign_top",
    "|- s1 : stage1_top",
    "|  |- fsm : accelerator_fsm",
    "|  |- bram : image_bram                    #(DEPTH = 16384)",
    "|  '- edges : stage1_edge_pipeline",
    "|     |- win_gauss : LBuffer_WinGen        #(IMG_WIDTH = 128)",
    "|     |  |- line_buffer_pool : line_buffer_pool",
    "|     |  |  '- lb1_inst, lb0_inst : line_buffer_ram   #(DEPTH = 128)",
    "|     |  '- window_generator_3x3 : window_generator_3x3",
    "|     |- gauss : Convolution_Engine",
    "|     |- win_grad : LBuffer_WinGen         #(IMG_WIDTH = 126)   <- same module, 2nd instance",
    "|     |  '- (same contents, line_buffer_ram #(DEPTH = 126))",
    "|     '- grad : gradient_cross_engine",
    "'- s2 : stage2_top",
    "   |- ipu : integral_projection_unit",
    "   |- meu : multiplierless_extent_unit",
    "   '- hsd : hardware_shape_decision",
]
for i, s in enumerate(hier):
    text(124, py + 42 + 15.2 * i, s, 11.3)
text(124, py + 316, "Instance count: LBuffer_WinGen, line_buffer_pool, window_generator_3x3 x 2; line_buffer_ram x 4; "
     "all other modules x 1.", 11, mono=False, color="#333")

box(990, py, 900, 325, "Latency and timing (clock = 10 ns at 100 MHz)", fill="#ffffff", stroke="#777", tsize=14)
tim = [
    "Per-stage register latency (clocks):",
    "  bram 1 (rd_en -> pix_valid) | win_gauss 3 (line_buffer_pool 2 + window 1)",
    "  gauss 2 | win_grad 3 | grad 2   => pix_valid to edge_valid: 10 clocks",
    "  Window geometry: edge (x, y) needs pixel (x+2, y+2);",
    "  measured: pixel (4, 4) in -> edge (2, 2) out = 10 clocks.",
    "Per frame: 16,384 pixels -> 15,876 Gaussian (126 x 126) -> 15,376 edge (124 x 124)",
    "Cycle n = value after the n-th rising edge since reset release (simulated):",
    "  first pix_valid 2, first edge_valid 528, last pix_valid 16,385,",
    "  last edge (edge_last) 16,395, frame_end pulse 16,396",
    "  frame_end -> class_valid: 25 .. 71 (mean 39); upper bound 250",
    "  reset -> class_valid: 16,421 .. 16,467 (mean 16,435) = about 164 us",
    "Stage 2 adds no stall: ipu and meu update in the same clock as each edge pixel.",
    "Source: Icarus Verilog 12 run of TestTrafficSignTop on the 40-image set",
    "  (34 / 40 correct, all 40 bit-exact vs golden model) and Test.hex probe.",
]
for i, s in enumerate(tim):
    text(1004, py + 42 + 19 * i, s, 11.8, mono=not s.startswith(("Per", "Clock", "Stage 2", "Source")))

add("</g>")
add("</svg>")

path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "block_diagram.svg")
with open(path, "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(out))
print("wrote", path)
