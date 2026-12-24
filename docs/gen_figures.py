#!/usr/bin/env python
"""Ve cac hinh chi tiet cho tung khoi (bao cao Chuong 3, Figure 3.2 .. 3.34) theo RTL hien tai.

    python docs/gen_figures.py [--dataset DIR]      -> docs/figures/*.svg

Moi khoi ghi "ten_instance : ten_module" dung nhu trong RTL. Chi dung thu vien chuan.
Figure 3.4 doc docs/figures/data/fsm_trace.csv (sinh bang docs/figures/data/tb_fsm_timing.v, Icarus Verilog).
Figure 3.12 va 3.34 can anh dataset/hex/*.hex (dataset chi luu cuc bo, khong commit); neu khong co thi bo qua.
Muon co PNG: mo SVG bang trinh duyet / Inkscape roi xuat anh.
"""
import math
import os
import sys
from xml.sax.saxutils import escape as esc

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, "figures")

C1, C1S = "#eaf2fb", "#2f6db3"      # Stage 1
C2, C2S = "#eaf7ee", "#2e8b57"      # Stage 2
CTL, CTLS = "#f4ecfa", "#6a1b9a"    # dieu khien
MEM, MEMS = "#fff3d6", "#b8860b"    # bo nho
REG, REGS = "#e8e8e8", "#333"       # thanh ghi
BUS = "#b03a2e"
GRY = "#666"
INST = "#7a3e00"
MONO = "Consolas, 'DejaVu Sans Mono', monospace"


class Svg:
    def __init__(self, w, h, title=None, subtitle=None):
        self.w, self.h, self.o = w, h, []
        self.add('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" '
                 'font-family="Arial, Helvetica, sans-serif">' % (w, h, w, h))
        self.add('<defs><marker id="arr" markerWidth="10" markerHeight="8" refX="9" refY="4" orient="auto">'
                 '<path d="M0,0 L10,4 L0,8 z" fill="context-stroke"/></marker></defs>')
        self.add('<rect width="100%" height="100%" fill="#ffffff"/>')
        if title:
            self.text(w // 2, 28, title, 19, "middle", "#111", False, "bold")
        if subtitle:
            self.text(w // 2, 49, subtitle, 12.5, "middle", "#444", False)

    def add(self, s):
        self.o.append(s)

    def text(self, x, y, s, size=12, anchor="start", color="#222", mono=True, weight="normal", italic=False):
        f = ' font-family="%s"' % MONO if mono else ""
        it = ' font-style="italic"' if italic else ""
        self.add('<text x="%s" y="%s" font-size="%s" fill="%s" text-anchor="%s" font-weight="%s"%s%s '
                 'xml:space="preserve">%s</text>' % (x, y, size, color, anchor, weight, f, it, esc(str(s))))

    def lines(self, x, y, ls, size=11.5, color="#222", mono=False, step=None, anchor="start"):
        st = step or size + 4.5
        for i, s in enumerate(ls):
            self.text(x, y + i * st, s, size, anchor, color, mono)

    def rect(self, x, y, w, h, fill="#fff", stroke="#333", sw=1.5, rx=4, dash=None):
        d = ' stroke-dasharray="%s"' % dash if dash else ""
        self.add('<rect x="%s" y="%s" width="%s" height="%s" rx="%s" fill="%s" stroke="%s" stroke-width="%s"%s/>'
                 % (x, y, w, h, rx, fill, stroke, sw, d))

    def box(self, x, y, w, h, title=None, sub=None, body=(), fill="#fff", stroke="#333", tsize=13, bsize=11,
            tcolor="#111", mono_body=False, center=False, dash=None, rx=5):
        self.rect(x, y, w, h, fill, stroke, 1.5, rx, dash)
        yy = y
        if title:
            yy += tsize + 6
            if center:
                self.text(x + w / 2, yy, title, tsize, "middle", tcolor, False, "bold")
            else:
                self.text(x + 8, yy, title, tsize, "start", tcolor, False, "bold")
        if sub:
            for s in ([sub] if isinstance(sub, str) else sub):
                yy += tsize - 1
                if center:
                    self.text(x + w / 2, yy, s, tsize - 2.5, "middle", INST)
                else:
                    self.text(x + 8, yy, s, tsize - 2.5, "start", INST)
        yy += 6
        for s in body:
            yy += bsize + 4
            if center:
                self.text(x + w / 2, yy, s, bsize, "middle", "#222", mono_body)
            else:
                self.text(x + 10, yy, s, bsize, "start", "#222", mono_body)

    def reg(self, x, y, w, h, name, sub=None, en=None):
        """Thanh ghi (D flip-flop): hop xam co tam giac clock o canh duoi."""
        self.rect(x, y, w, h, REG, REGS, 1.5, 2)
        self.text(x + w / 2, y + h / 2 + (0 if sub else 4), name, 11.5, "middle", "#111", True, "bold")
        if sub:
            self.text(x + w / 2, y + h / 2 + 14, sub, 10, "middle", "#333", True)
        self.add('<polyline points="%s,%s %s,%s %s,%s" fill="none" stroke="#333" stroke-width="1.2"/>'
                 % (x + w / 2 - 6, y + h, x + w / 2, y + h - 7, x + w / 2 + 6, y + h))
        if en:
            self.text(x + 3, y - 3, en, 9.5, "start", GRY)

    def op(self, cx, cy, sym, r=15, fill="#fff"):
        """Bo cong / tru / so sanh: hinh tron co ky hieu."""
        self.add('<circle cx="%s" cy="%s" r="%s" fill="%s" stroke="#333" stroke-width="1.5"/>' % (cx, cy, r, fill))
        self.text(cx, cy + 5, sym, 14 if len(sym) == 1 else 11, "middle", "#111", True, "bold")

    def mux(self, x, y, w, h, label="MUX", sel_top=True):
        """Mux hinh thang (dau vao ben trai, dau ra ben phai)."""
        d = h * 0.18
        self.add('<polygon points="%s,%s %s,%s %s,%s %s,%s" fill="#fff" stroke="#333" stroke-width="1.5"/>'
                 % (x, y, x + w, y + d, x + w, y + h - d, x, y + h))
        self.text(x + w / 2, y + h / 2 + 4, label, 9.5, "middle", "#333", False)

    def arrow(self, pts, label=None, lx=None, ly=None, color="#1a1a1a", sw=1.5, size=10.5, anchor="start", dash=None,
              head=True):
        d = ' stroke-dasharray="%s"' % dash if dash else ""
        m = ' marker-end="url(#arr)"' if head else ""
        self.add('<polyline points="%s" fill="none" stroke="%s" stroke-width="%s"%s%s/>'
                 % (" ".join("%s,%s" % p for p in pts), color, sw, m, d))
        if label is not None:
            self.text(lx, ly, label, size, anchor, color)

    def line(self, pts, color="#1a1a1a", sw=1.5, dash=None):
        self.arrow(pts, color=color, sw=sw, dash=dash, head=False)

    def dot(self, x, y, color="#1a1a1a", r=3.2):
        self.add('<circle cx="%s" cy="%s" r="%s" fill="%s"/>' % (x, y, r, color))

    def note(self, x, y, ls, size=11, color="#333"):
        self.lines(x, y, ls, size, color, False)

    def save(self, name):
        self.add("</svg>")
        p = os.path.join(OUT, name + ".svg")
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(self.o))
        print("wrote", os.path.relpath(p, ROOT))


def legend_reg(s, x, y):
    """Chu thich ky hieu chung cho cac hinh datapath."""
    s.rect(x, y, 300, 66, "#fff", "#999", 1, 2)
    s.reg(x + 10, y + 10, 34, 24, "R")
    s.text(x + 52, y + 27, "register (D flip-flop, async reset)", 10.5, mono=False)
    s.op(x + 27, y + 50, "+", 9)
    s.text(x + 52, y + 54, "adder / subtractor / comparator", 10.5, mono=False)


# ======================================================================
# Figure 3.1: so do khoi tong the (ban gon)
# ======================================================================
def fig_system_overview():
    s = Svg(1500, 640, "Figure 3.1: Overall block diagram of the traffic sign shape recognition accelerator",
            "traffic_sign_top: 128 x 128 x 4-bit image, 1 pixel / clock, 0 DSP, no CPU. Blocks: instance : module.")
    s.box(110, 70, 1260, 500, "traffic_sign_top", fill="#fbfbfb", stroke="#333", tsize=14)
    for n, y in [("clk", 140), ("reset", 165), ("edge_threshold[4:0]", 190)]:
        s.arrow([(5, y), (128, y)], n, 4, y - 4, size=9.5)
    # Stage 1
    s.box(130, 105, 1220, 210, "s1 : stage1_top  (Stage 1: approximate edge detection)", fill=C1, stroke=C1S,
          tcolor=C1S, tsize=12.5)
    s.box(150, 140, 170, 70, "fsm", sub="accelerator_fsm", body=("master FSM, x / y",), fill=CTL, stroke=CTLS,
          tsize=12, center=True)
    s.box(150, 240, 170, 60, "bram", sub="image_bram", body=("16,384 x 4 bit",), fill=MEM, stroke=MEMS, tsize=12,
          center=True)
    s.arrow([(235, 210), (235, 238)], "rd_en, rd_addr", 242, 228, size=9.5)
    s.box(370, 140, 960, 160, "edges : stage1_edge_pipeline", fill="#f6faff", stroke=C1S, tsize=12)
    blk = [("win_gauss", "LBuffer_WinGen", "3x3 window (W=128)"), ("gauss", "Convolution_Engine", "Gaussian cross"),
           ("win_grad", "LBuffer_WinGen", "3x3 window (W=126)"), ("grad", "gradient_cross_engine", "|dx|+|dy| >= T")]
    x = 390
    for i, (a, b, c) in enumerate(blk):
        s.box(x, 180, 210, 80, a, sub=b, body=(c,), stroke=C1S, tsize=12, bsize=10.5, center=True)
        if i < 3:
            s.arrow([(x + 210, 220), (x + 228, 220)])
        x += 230
    s.arrow([(320, 270), (345, 270), (345, 220), (388, 220)], "pixel", 326, 262, size=9.5)
    s.text(1240, 290, "latency 10 clocks", 10, "middle", GRY, False)
    # luong edge
    s.line([(1290, 220), (1360, 220), (1360, 330), (240, 330), (240, 440)], color=BUS, sw=2.2)
    s.text(700, 324, "edge_valid, edge_pixel, edge_x, edge_y (124 x 124 per frame)", 11, "middle", BUS)

    # Stage 2
    s.box(130, 370, 1220, 185, "s2 : stage2_top  (Stage 2: parallel shape recognition, one pass)", fill=C2,
          stroke=C2S, tcolor=C2S, tsize=12.5)
    s.box(260, 410, 270, 60, "ipu", sub="integral_projection_unit", body=("P_H[y], P_V[x]",), stroke=C2S, tsize=12,
          center=True)
    s.box(260, 480, 270, 60, "meu", sub="multiplierless_extent_unit", body=("RL, RR, HAS per row",), stroke=C2S,
          tsize=12, center=True)
    s.dot(240, 440)
    s.arrow([(240, 440), (258, 440)], color=BUS, sw=2)
    s.arrow([(240, 440), (240, 510), (258, 510)], color=BUS, sw=2)
    s.box(700, 420, 300, 110, "hsd", sub="hardware_shape_decision", body=("trim, size / aspect,", "row widths,",
                                                                          "decision tree"), stroke=C2S, tsize=12,
          center=True)
    s.arrow([(530, 440), (698, 440)], "features", 560, 433, size=9.5)
    s.arrow([(530, 510), (698, 510)])
    s.arrow([(698, 475), (532, 475)], "rd_row, rd_col", 560, 468, size=9.5, color=CTLS)
    s.arrow([(150, 200), (120, 200), (120, 398), (850, 398), (850, 418)], color=CTLS, sw=1.4)
    s.text(860, 412, "frame_end -> start", 10, color=CTLS)
    for n, y in [("shape_class[2:0]", 450), ("class_valid", 475), ("decision_done", 500)]:
        s.arrow([(1000, y), (1495, y)], n, 1030, y - 4, size=10.5)
    s.arrow([(290, 140), (290, 88), (1495, 88)], color=GRY, dash="5,3", head=True)
    s.text(1385, 84, "acc_busy", 10.5, color=GRY)
    s.note(110, 600, ["Reset -> class_valid: 16,422 .. 16,467 clocks (mean 16,436), about 164 us at 100 MHz "
                      "(XSim and Icarus, 40 test images). Details of each block: Figures 3.2 to 3.17."], 11.5)
    s.save("fig3_01_system_block_diagram")


# ======================================================================
# Figure 3.2: status management block (master FSM)
# ======================================================================
def fig_fsm_block():
    s = Svg(1320, 700, "Figure 3.2: Status management block (master FSM)",
            "fsm : accelerator_fsm #(IMG_WIDTH = 128, IMG_HEIGHT = 128), instantiated once inside s1 : stage1_top")
    s.box(70, 70, 1010, 580, "fsm : accelerator_fsm", fill="#fbfbfb", stroke=CTLS, tcolor=CTLS, tsize=15)
    # Inputs
    s.arrow([(10, 120), (70, 120)], "clk", 10, 113)
    s.arrow([(10, 145), (70, 145)], "reset", 10, 138)
    s.text(10, 160, "(async, high)", 9, color=GRY)
    s.arrow([(10, 230), (120, 230)], "edge_last", 8, 222)
    s.text(8, 246, "(from s1)", 9.5, color=GRY)

    # Next-state logic + state register
    s.box(120, 110, 250, 175, "Next-state logic", body=(
        "IDLE    -> PREFILL  always",
        "PREFILL -> COMPUTE  prefill_end",
        "COMPUTE -> FLUSH    last_pixel",
        "FLUSH   -> DONE     edge_last",
        "DONE    -> DONE",
        "otherwise: stay",
    ), fill=CTL, stroke=CTLS, bsize=10.5, mono_body=True)
    s.reg(420, 170, 120, 60, "current_state", "[2:0]")
    s.arrow([(370, 200), (420, 200)], "next_state", 372, 193, size=9.5)
    s.line([(540, 200), (570, 200), (570, 310), (245, 310)])
    s.arrow([(245, 310), (245, 285)])
    s.dot(570, 200)
    s.text(380, 305, "current_state", 9.5)

    # Position decode
    s.box(120, 370, 300, 105, "Position decode (comparators)", body=(
        "last_col    = (x_cnt == 127)",
        "prefill_end = last_col && (y_cnt == 1)",
        "last_pixel  = last_col && (y_cnt == 127)",
    ), fill="#fff", stroke=C1S, bsize=10.5, mono_body=True)
    s.arrow([(200, 370), (200, 285)])
    s.text(206, 350, "prefill_end, last_pixel", 9.5)

    # Output decode
    s.box(620, 110, 260, 105, "Output decode (from state)", body=(
        "rd_en    = PREFILL || COMPUTE",
        "acc_busy = !IDLE && !DONE",
        "acc_done = DONE",
    ), fill=CTL, stroke=CTLS, bsize=10.5, mono_body=True)
    s.arrow([(570, 200), (570, 160), (620, 160)])

    # Coordinate counters (x, y)
    s.box(470, 370, 280, 120, "Coordinate counters (x, y)", body=(
        "enable = rd_en (PREFILL or COMPUTE)",
        "x_cnt <= last_col ? 0 : x_cnt + 1",
        "y_cnt <= last_col ? y_cnt + 1 : y_cnt",
    ), fill="#fff", stroke=C1S, bsize=10.5)
    s.reg(490, 520, 100, 46, "x_cnt", "[6:0]")
    s.reg(630, 520, 100, 46, "y_cnt", "[6:0]")
    s.arrow([(540, 490), (540, 520)])
    s.arrow([(680, 490), (680, 520)])
    s.line([(540, 566), (540, 590), (450, 590), (450, 440)])
    s.arrow([(450, 440), (420, 440)])
    s.text(455, 585, "x_cnt, y_cnt", 9.5)
    # Read address counter
    s.box(790, 370, 260, 120, "Read address counter", body=(
        "enable = rd_en",
        "rd_addr <= rd_addr + 1",
        "separate counter: no y*128 + x",
        "product (no multiplier)",
    ), fill="#fff", stroke=C1S, bsize=10.5)
    s.reg(860, 520, 120, 46, "rd_addr", "[13:0]")
    s.arrow([(920, 490), (920, 520)])

    # pix_valid and frame_end registers
    s.reg(940, 120, 120, 50, "pix_valid", "D = rd_en")
    s.arrow([(880, 145), (940, 145)])
    s.reg(925, 250, 160, 60, "frame_end", "D = FLUSH && edge_last")
    s.line([(95, 230), (95, 625), (910, 625), (910, 295)])
    s.arrow([(910, 295), (925, 295)])
    s.dot(95, 230)
    s.text(600, 620, "edge_last", 9.5)
    s.arrow([(570, 310), (895, 310), (895, 270), (925, 270)])
    s.text(720, 305, "current_state (== S_FLUSH)", 9.5)

    # Outputs
    s.arrow([(880, 125), (905, 125), (905, 95), (1315, 95)], "rd_en", 1090, 89, size=10.5)
    s.text(1150, 89, "-> bram", 9.5, color=GRY)
    s.arrow([(1060, 145), (1315, 145)], "pix_valid", 1090, 139, size=10.5)
    s.text(1170, 139, "-> edges", 9.5, color=GRY)
    s.arrow([(880, 200), (1315, 200)], "acc_busy, acc_done", 1090, 194, size=10.5)
    s.arrow([(1085, 280), (1315, 280)], "frame_end", 1090, 274, size=10.5)
    s.text(1170, 274, "-> s2 (start)", 9.5, color=GRY)
    s.arrow([(980, 543), (1315, 543)], "rd_addr[13:0]", 1090, 537, size=10.5)
    s.text(1200, 537, "-> bram", 9.5, color=GRY)
    s.arrow([(730, 543), (760, 543), (760, 600), (1315, 600)], "x_cnt, y_cnt [6:0]", 1090, 594, size=10.5,
            color=GRY, dash="4,3")
    s.text(1090, 615, "(not used downstream)", 9.5, color=GRY)
    s.note(70, 678, ["All registers: clk and asynchronous active-high reset. acc_done is not used at the top level. "
                     "edge_x / edge_y come from the counters inside stage1_edge_pipeline, not from x_cnt / y_cnt."],
           10.5)
    s.save("fig3_02_fsm_block")


# ======================================================================
# Figure 3.3: state diagram of the master FSM
# ======================================================================
def state_bubble(s, cx, cy, name, ls, rw=95, rh=48, fill=CTL, stroke=CTLS):
    s.add('<ellipse cx="%s" cy="%s" rx="%s" ry="%s" fill="%s" stroke="%s" stroke-width="2"/>'
          % (cx, cy, rw, rh, fill, stroke))
    s.text(cx, cy - 10 + (0 if ls else 14), name, 14, "middle", "#111", True, "bold")
    for i, l in enumerate(ls):
        s.text(cx, cy + 8 + 14 * i, l, 10.5, "middle", "#333", False)


def self_loop(s, cx, cy, side, label, rw=95, rh=48, color="#1a1a1a"):
    if side == "top":
        x1, y1, x2, y2 = cx - 25, cy - rh + 3, cx + 25, cy - rh + 3
        s.add('<path d="M%s,%s C%s,%s %s,%s %s,%s" fill="none" stroke="%s" stroke-width="1.5" marker-end="url(#arr)"/>'
              % (x1, y1, x1 - 20, y1 - 60, x2 + 20, y2 - 60, x2, y2, color))
        s.text(cx, y1 - 52, label, 10.5, "middle", color)
    else:
        x1, y1, x2, y2 = cx - 25, cy + rh - 3, cx + 25, cy + rh - 3
        s.add('<path d="M%s,%s C%s,%s %s,%s %s,%s" fill="none" stroke="%s" stroke-width="1.5" marker-end="url(#arr)"/>'
              % (x1, y1, x1 - 20, y1 + 60, x2 + 20, y2 + 60, x2, y2, color))
        s.text(cx, y1 + 62, label, 10.5, "middle", color)


def fig_fsm_states():
    s = Svg(1240, 640, "Figure 3.3: State diagram of the master FSM (accelerator_fsm)",
            "State register current_state[2:0], encodings as in FSM.v. Clock counts measured in simulation "
            "(Icarus Verilog, 128 x 128 image).")
    P = {"IDLE": (150, 220), "PREFILL": (500, 220), "COMPUTE": (880, 220), "FLUSH": (880, 450), "DONE": (500, 450)}
    info = {"IDLE": ("S_IDLE (0)", ["all outputs inactive", "1 clock after reset"]),
            "PREFILL": ("S_PREFILL (1)", ["rd_en = 1, acc_busy = 1", "rows 0-1: 256 clocks"]),
            "COMPUTE": ("S_COMPUTE (2)", ["rd_en = 1, acc_busy = 1", "rows 2-127: 16,128 clocks"]),
            "FLUSH": ("S_FLUSH (3)", ["rd_en = 0, acc_busy = 1", "pipeline drain: 11 clocks"]),
            "DONE": ("S_DONE (4)", ["acc_done = 1, acc_busy = 0", "until the next reset"])}
    RW, RH = 115, 50
    for k, (n, l) in info.items():
        state_bubble(s, P[k][0], P[k][1], n, l, rw=RW, rh=RH)
    # chuyen trang thai
    s.arrow([(150 + RW, 220), (500 - RW, 220)])
    s.text(325, 210, "always", 11, "middle", CTLS)
    s.text(325, 238, "(automatic start)", 9.5, "middle", "#555", False)
    s.arrow([(500 + RW, 220), (880 - RW, 220)])
    s.text(690, 210, "prefill_end", 11, "middle", CTLS)
    s.text(690, 238, "x_cnt = 127, y_cnt = 1", 9.5, "middle", "#555", False)
    s.arrow([(880, 220 + RH), (880, 450 - RH)])
    s.text(890, 330, "last_pixel", 11, "start", CTLS)
    s.text(890, 346, "x_cnt = 127, y_cnt = 127", 9.5, "start", "#555", False)
    s.arrow([(880 - RW, 450), (500 + RW, 450)])
    s.text(690, 440, "edge_last", 11, "middle", CTLS)
    s.text(690, 468, "edge (125, 125) valid", 9.5, "middle", "#555", False)
    s.text(690, 484, "also: frame_end pulse", 9.5, "middle", BUS, False)
    self_loop(s, 500, 220, "top", "!prefill_end", RW, RH)
    self_loop(s, 880, 220, "top", "!last_pixel", RW, RH)
    self_loop(s, 880, 450, "bottom", "!edge_last", RW, RH)
    self_loop(s, 500, 450, "bottom", "always (one frame per reset)", RW, RH)
    s.arrow([(150, 380), (150, 220 + RH)], color=BUS, sw=2)
    s.text(158, 375, "reset = 1 (asynchronous)", 11, color=BUS)
    s.text(158, 391, "from any state", 9.5, color=BUS, mono=False)
    s.note(60, 590, [
        "prefill_end = (x_cnt == 127) && (y_cnt == 1); last_pixel = (x_cnt == 127) && (y_cnt == 127); "
        "edge_last = edge_valid && (edge_x == 125) && (edge_y == 125), generated in stage1_top.",
        "frame_end is a registered 1-clock pulse: frame_end <= (state == S_FLUSH) && edge_last. Unused encodings 5..7 "
        "go to S_IDLE (default branch).",
    ], 10.8)
    s.save("fig3_03_fsm_states")


# ======================================================================
# Figure 3.4: timing of the master FSM (from simulation trace)
# ======================================================================
def read_trace():
    p = os.path.join(OUT, "data", "fsm_trace.csv")
    rows = {}
    with open(p) as f:
        hdr = f.readline().strip().split(",")
        for ln in f:
            v = ln.strip().split(",")
            if len(v) != len(hdr):
                continue
            d = dict(zip(hdr, v))
            rows.setdefault(int(d["cyc"]), d)
    return rows


STATE_NAMES = {"0": "IDLE", "1": "PREFILL", "2": "COMPUTE", "3": "FLUSH", "4": "DONE"}


def wave_panel(s, x0, y0, cycles, rows, sigs, cw, title, labels=None):
    """Ve mot o dang song: moi cot = 1 chu ky (gia tri sau canh len)."""
    s.text(x0, y0 - 10, title, 12.5, mono=False, weight="bold")
    lab_w = 150
    rh = 30
    xs = x0 + lab_w
    n = len(cycles)
    # Luoi va so chu ky
    for i, c in enumerate(cycles):
        x = xs + i * cw
        s.line([(x, y0), (x, y0 + rh * (len(sigs) + 2))], "#ddd", 1)
        s.text(x + cw / 2, y0 + 12, labels[i] if labels else str(c), 9.5, "middle", "#555")
    s.line([(xs + n * cw, y0), (xs + n * cw, y0 + rh * (len(sigs) + 2))], "#ddd", 1)
    s.text(x0, y0 + 12, "cycle", 10, color="#555")
    # clk
    y = y0 + rh
    s.text(x0, y + 19, "clk", 11)
    pts = []
    for i in range(n):
        x = xs + i * cw
        pts += [(x, y + 24), (x, y + 6), (x + cw / 2, y + 6), (x + cw / 2, y + 24)]
    pts.append((xs + n * cw, y + 24))
    s.line(pts, "#333", 1.3)
    for k, (name, key, kind) in enumerate(sigs):
        y = y0 + rh * (k + 2)
        s.text(x0, y + 19, name, 11)
        vals = [rows[c][key] if c in rows else "x" for c in cycles] if key else None
        if kind == "bit":
            pts = []
            for i, v in enumerate(vals):
                x = xs + i * cw
                yy = y + 6 if v == "1" else y + 24
                if pts and pts[-1][1] != yy:
                    pts.append((x, yy))
                elif not pts:
                    pts.append((x, yy))
                pts.append((x + cw, yy))
            col = "#1f4e8c"
            s.line(pts, col, 1.8)
        else:
            i = 0
            while i < n:
                j = i
                while j + 1 < n and vals[j + 1] == vals[i]:
                    j += 1
                xa, xb = xs + i * cw, xs + (j + 1) * cw
                v = vals[i]
                txt = STATE_NAMES.get(v, v) if kind == "state" else v
                fill = "#fde0dc" if v == "x" else "#fff"
                s.add('<polygon points="%s,%s %s,%s %s,%s %s,%s %s,%s %s,%s" fill="%s" stroke="#1f4e8c" '
                      'stroke-width="1.3"/>' % (xa + 3, y + 6, xb - 3, y + 6, xb, y + 15, xb - 3, y + 24, xa + 3,
                                                y + 24, xa, y + 15, fill))
                if (xb - xa) > 8 * len(txt) * 0.75 or (xb - xa) >= cw:
                    s.text((xa + xb) / 2, y + 19, txt if (xb - xa) > 6.2 * len(txt) else txt[:max(1, int((xb - xa) / 6.5))],
                           9.5, "middle", "#111")
                i = j + 1
    return y0 + rh * (len(sigs) + 2)


def fig_fsm_timing():
    rows = read_trace()
    s = Svg(1240, 1110, "Figure 3.4: Timing of the master FSM at the start and the end of a frame",
            "Simulated waveforms (Icarus Verilog, traffic_sign_top with Test.hex). Cycle n = value after the n-th rising "
            "clock edge since reset was released.")
    sig = [("reset", "reset", "bit"), ("state", "state", "state"), ("rd_en", "rd_en", "bit"),
           ("rd_addr[13:0]", "rd_addr", "val"), ("x_cnt[6:0]", "x_cnt", "val"), ("y_cnt[6:0]", "y_cnt", "val"),
           ("pix_valid", "pix_valid", "bit"), ("pixel[3:0]", "pixel", "val"), ("edge_valid", "edge_valid", "bit"),
           ("edge_x[6:0]", "edge_x", "val"), ("edge_last", "edge_last", "bit"), ("frame_end", "frame_end", "bit"),
           ("acc_busy", "acc_busy", "bit"), ("acc_done", "acc_done", "bit")]
    sig_s = [x for x in sig if x[1] not in ("edge_x", "edge_last", "frame_end", "acc_done")]
    y = wave_panel(s, 40, 90, [0, 0, 1, 2, 3, 4, 5, 6, 7, 8], rows, sig_s, 100,
                   "a) Start of frame: automatic start after reset, PREFILL begins, pix_valid 1 clock after rd_en",
                   ["reset", "reset", "1", "2", "3", "4", "5", "6", "7", "8"])
    s.note(190, y + 16, ["rd_en rises in cycle 1 (IDLE lasts one clock). The BRAM output is unknown (x) until the first "
                        "read completes; pix_valid masks it."], 10.5, "#555")
    sig_e = [x for x in sig if x[1] not in ("reset", "x_cnt")]
    y = wave_panel(s, 40, y + 75, list(range(16382, 16400)), rows, sig_e, 57,
                   "b) End of frame: last pixel read, 11-clock FLUSH, edge_last at (125, 125), frame_end pulse, DONE")
    s.note(190, y + 16, [
        "Last read in cycle 16,384 (rd_addr 16,383), last pix_valid in 16,385; the last edge sample (125, 125) appears "
        "10 clocks later in 16,395 with edge_last;",
        "frame_end is high in cycle 16,396 together with the move to DONE. After the last read rd_addr, x_cnt and "
        "y_cnt wrap to 0 (not used any more).",
        "Cycle numbers count rising edges after reset release; TestStage1Top samples one edge later and so prints "
        "frame_end at 16,397."], 10.5, "#555")
    s.save("fig3_04_fsm_timing")


# ======================================================================
# Figure 3.5: image memory
# ======================================================================
def fig_image_bram():
    s = Svg(1000, 430, "Figure 3.5: Block diagram of the image memory",
            "bram : image_bram #(DATA_WIDTH = 4, DEPTH = 16384, INIT_FILE = \"Test.hex\"), instantiated once inside s1 : stage1_top")
    s.box(150, 75, 640, 300, "bram : image_bram", fill="#fbfbfb", stroke=MEMS, tcolor=MEMS, tsize=15)
    s.box(330, 115, 220, 230, "mem [0 .. 16383]", sub="reg [3:0] mem [0:DEPTH-1]", body=(
        "16,384 words x 4 bits",
        "= 65,536 bits",
        "raster order:",
        "word = y * 128 + x",
        "(address made by the FSM",
        "counter, no multiplier)",
        "",
        "initial: $readmemh(INIT_FILE)",
        "one pixel (hex digit) per line",
    ), fill=MEM, stroke=MEMS, bsize=11)
    s.reg(620, 200, 110, 60, "rd_data", "[3:0]")
    s.arrow([(550, 230), (620, 230)], "data", 560, 222, size=9.5)
    s.arrow([(40, 180), (330, 180)], "rd_addr[13:0]", 45, 172)
    s.arrow([(40, 240), (230, 240), (230, 360), (600, 360), (600, 250), (620, 250)])
    s.text(45, 232, "rd_en", 11)
    s.text(470, 355, "enable (rd_en)", 9.5)
    s.arrow([(40, 320), (150, 320)], "clk", 45, 313)
    s.arrow([(730, 230), (960, 230)], "rd_data[3:0]", 800, 222)
    s.text(800, 246, "= pixel (stage1_top)", 10, color=GRY)
    s.note(40, 400, ["Synchronous read: the address given with rd_en in clock n appears on rd_data in clock n+1; "
                     "the FSM forms pix_valid = rd_en delayed by 1 clock.",
                     "No reset and no write port in the RTL (read-only after $readmemh). Vivado is expected to map it to "
                     "block RAM (about 2 x RAMB36); Vivado synthesis not yet run."], 10.5)
    s.save("fig3_05_image_bram")


# ======================================================================
# Figure 3.6: line buffer pool
# ======================================================================
def fig_line_buffer():
    s = Svg(1240, 640, "Figure 3.6: Block diagram of the line buffer pool",
            "line_buffer_pool : line_buffer_pool #(DATA_WIDTH = 4, IMG_WIDTH = W). Used twice: inside win_gauss (W = 128) "
            "and inside win_grad (W = 126).")
    s.box(110, 70, 1000, 500, "line_buffer_pool", sub="instance name = module name (in LBuffer_WinGen.v)", fill="#fbfbfb",
          stroke=C1S, tcolor=C1S, tsize=15)
    # inputs
    s.arrow([(10, 140), (110, 140)], "in_valid", 10, 133)
    s.arrow([(10, 300), (110, 300)], "in_pixel[3:0]", 10, 293)
    s.text(10, 316, "(row i)", 9.5, color=GRY)
    # ptr counter
    s.box(140, 110, 200, 70, "Column pointer ptr", body=("0 .. W-1, wraps; +1 on in_valid", "[6:0] (log2 W bits)"),
          stroke=C1S, bsize=10.5)
    s.arrow([(110, 140), (140, 140)])
    # stage A
    s.text(380, 193, "Stage A (clock enable = in_valid)", 12, color=C1S, mono=False, weight="bold")
    s.box(380, 200, 200, 130, "lb1_inst : line_buffer_ram", sub="#(DEPTH = W)", body=(
        "holds row i-1", "ce = in_valid, addr = ptr", "din = in_pixel", "dout = mem[addr] (old),", "then mem[addr] <= din"),
          fill=MEM, stroke=MEMS, tsize=11.5, bsize=10.5)
    s.arrow([(340, 145), (360, 145), (360, 240), (380, 240)])
    s.text(345, 235, "ptr", 9.5)
    s.arrow([(110, 300), (300, 300), (300, 290), (380, 290)])
    s.dot(300, 300)
    s.reg(400, 380, 100, 46, "row2_a", "[3:0]", en="en: in_valid")
    s.arrow([(300, 300), (300, 403), (400, 403)])
    s.reg(400, 450, 100, 46, "ptr_a", "[6:0]", en="en: in_valid")
    s.arrow([(360, 240), (360, 473), (400, 473)])
    s.dot(360, 240)
    s.reg(400, 515, 100, 40, "valid_a", None)
    s.arrow([(130, 140), (130, 535), (400, 535)])
    s.dot(130, 140)
    # stage B
    s.text(640, 193, "Stage B (clock enable = valid_a)", 12, color=C1S, mono=False, weight="bold")
    s.box(640, 200, 200, 130, "lb0_inst : line_buffer_ram", sub="#(DEPTH = W)", body=(
        "holds row i-2", "ce = valid_a, addr = ptr_a", "din = lb1_dout", "dout = mem[addr] (old),", "then mem[addr] <= din"),
          fill=MEM, stroke=MEMS, tsize=11.5, bsize=10.5)
    s.arrow([(580, 260), (610, 260), (610, 290), (640, 290)])
    s.text(584, 253, "lb1_dout", 9.5)
    s.arrow([(500, 473), (620, 473), (620, 240), (640, 240)])
    s.text(625, 465, "ptr_a", 9.5)
    s.reg(680, 380, 100, 46, "row2_b", "[3:0]", en="en: valid_a")
    s.arrow([(500, 403), (680, 403)])
    s.reg(680, 450, 100, 46, "row1_b", "[3:0]", en="en: valid_a")
    s.arrow([(610, 260), (610, 340), (660, 340), (660, 473), (680, 473)])
    s.dot(610, 260)
    s.reg(680, 515, 100, 40, "out_valid", None)
    s.arrow([(500, 535), (680, 535)])
    s.dot(560, 535)
    s.arrow([(560, 535), (560, 560), (870, 560), (870, 345), (740, 345), (740, 330)], color="#555", dash="4,3")
    s.text(575, 556, "valid_a = ce of lb0_inst", 9.5, color="#555")
    # outputs
    s.arrow([(840, 260), (1230, 260)], "lb0_pixel[3:0]  row i-2", 1000, 253, size=10.5)
    s.arrow([(780, 473), (1230, 473)], "lb1_pixel[3:0]  row i-1", 1000, 466, size=10.5)
    s.arrow([(780, 403), (1230, 403)], "lb2_pixel[3:0]  row i", 1000, 396, size=10.5)
    s.arrow([(780, 535), (1230, 535)], "out_valid", 1000, 528, size=10.5)
    s.note(890, 300, ["All three outputs: same column x,", "latency 2 clocks,", "out_valid = in_valid delayed 2."], 10.5,
           C1S)
    s.note(20, 600, ["Memory: 2 x W x 4 bits (1,024 bits for W = 128, 1,008 bits for W = 126). line_buffer_ram is written "
                     "read-before-write and has no reset (Vivado may infer LUTRAM, SRL or BRAM).",
                     "The pointer only advances on in_valid, so gaps in the input stream are allowed."], 10.5)
    s.save("fig3_06_line_buffer_pool")


# ======================================================================
# Figure 3.7: 3x3 window generator
# ======================================================================
def fig_window():
    s = Svg(1060, 630, "Figure 3.7: Shift register structure of the 3x3 window generator",
            "window_generator_3x3 : window_generator_3x3 #(DATA_WIDTH = 4) inside LBuffer_WinGen; 2 instances in total "
            "(inside win_gauss and win_grad).")
    s.box(60, 70, 760, 420, "window_generator_3x3", sub="3 x 3 shift register grid, all nine registers enabled by win_en",
          fill="#fbfbfb", stroke=C1S, tcolor=C1S, tsize=15)
    s.text(140, 130, "left column", 11, "middle", "#555", False)
    s.text(370, 130, "centre column", 11, "middle", "#555", False)
    s.text(600, 130, "right column (newest)", 11, "middle", "#555", False)
    rows = [("lb0_pixel", "row i-2", "0"), ("lb1_pixel", "row i-1", "1"), ("lb2_pixel", "row i", "2")]
    for r, (lab, rl, k) in enumerate(rows):
        y = 150 + r * 105
        xs = [90, 320, 550]
        for c in range(3):
            s.reg(xs[c], y, 100, 52, "r%s%d" % (k, c), "[3:0]")
            # output tap
            s.arrow([(xs[c] + 50, y + 52), (xs[c] + 50, y + 80)], "p%s%d" % (k, c), xs[c] + 56, y + 76, size=11,
                    color=C1S)
        s.arrow([(1000, y + 26), (650, y + 26)], "%s[3:0]  (%s)" % (lab, rl), 840, y + 18, size=10.5)
        s.arrow([(550, y + 26), (420, y + 26)])
        s.arrow([(320, y + 26), (190, y + 26)])
    s.arrow([(1000, 465), (820, 465)], "win_en", 840, 457, size=10.5)
    s.text(840, 482, "(= out_valid of line_buffer_pool)", 9.5, color=GRY, mono=False)
    s.text(380, 480, "win_en: clock enable of r00 .. r22", 10.5, "middle", "#555", False)
    s.lines(60, 525, [
        "On every enabled clock the new column enters the right registers (r02, r12, r22) and the grid moves one column",
        "to the left (rk0 <= rk1, rk1 <= rk2). The outputs p00 .. p22 are wires from the registers; p11 is the centre.",
        "In the wrapper LBuffer_WinGen, win_valid = out_valid delayed by 1 clock (= in_valid + 3). With the newest pixel",
        "at (x, y) the window centre is (x-1, y-1); it is complete only for x >= 2 and y >= 2, which the coordinate",
        "counters after each LBuffer_WinGen instance check.",
    ], 11, step=17)
    s.save("fig3_07_window_generator")


# ======================================================================
# Figure 3.8: Stage 1 edge pipeline
# ======================================================================
def fig_stage1_pipeline():
    s = Svg(1470, 640, "Figure 3.8: Block diagram of the Stage 1 edge pipeline",
            "edges : stage1_edge_pipeline inside s1 : stage1_top. One module LBuffer_WinGen is instantiated twice "
            "(win_gauss, win_grad) with different IMG_WIDTH.")
    s.box(130, 70, 1150, 470, "edges : stage1_edge_pipeline", fill="#fbfbfb", stroke=C1S, tcolor=C1S, tsize=15)
    s.arrow([(10, 160), (160, 160)], "in_valid", 10, 152)
    s.text(10, 176, "(= pix_valid)", 9.5, color=GRY)
    s.arrow([(10, 220), (160, 220)], "in_pixel[3:0]", 10, 212)
    s.text(10, 236, "(= pixel)", 9.5, color=GRY)
    s.arrow([(10, 100), (1080, 100), (1080, 130)], "edge_threshold[4:0]", 10, 92, color=GRY, dash="5,3")

    def wg(x, inst, wpar, nth):
        s.box(x, 130, 200, 150, inst + " : LBuffer_WinGen", sub=("#(IMG_WIDTH = %d)" % wpar, "instance %d of 2" % nth),
              body=("line_buffer_pool (2 clk)", "+ window_generator_3x3", "+ win_valid register", "latency 3 clocks"),
              fill=C1, stroke=C1S, tsize=12, bsize=10.5)

    wg(160, "win_gauss", 128, 1)
    s.box(160, 330, 200, 150, "Coordinate counters (ax, ay)", body=(
        "count a_valid, wrap at 127", "a_full = a_valid &&", "  ax >= 2 && ay >= 2", "centre = (ax-1, ay-1)"),
        stroke=C1S, tsize=11.5, bsize=10.5)
    s.arrow([(260, 280), (260, 330)], "a_valid", 266, 310, size=10)
    s.box(430, 130, 200, 150, "gauss : Convolution_Engine", sub="Gaussian cross",
          body=("g = ((p11<<2) + p01 + p10", "     + p12 + p21 + 4) >> 3", "0 .. 15, 0 multipliers", "latency 2 clocks"),
          fill="#fff", stroke=C1S, tsize=11.5, bsize=10.5)
    s.arrow([(360, 205), (430, 205)], "p01,p10,", 364, 190, size=9.5)
    s.text(364, 225, "p11,p12,p21", 9.5)
    s.arrow([(360, 405), (530, 405), (530, 280)], "in_valid = a_full", 368, 398, size=10)
    s.text(368, 420, "in_x, in_y = (ax-1, ay-1)", 10)
    wg(700, "win_grad", 126, 2)
    s.arrow([(630, 205), (700, 205)], "g_valid,", 634, 190, size=9.5)
    s.text(634, 225, "g_pixel", 9.5)
    s.box(700, 330, 200, 150, "Coordinate counters (bx, by)", body=(
        "count b_valid, wrap at 125", "b_full = b_valid &&", "  bx >= 2 && by >= 2", "centre = (bx, by) in the",
        "original image"), stroke=C1S, tsize=11.5, bsize=10.5)
    s.arrow([(800, 280), (800, 330)], "b_valid", 806, 310, size=10)
    s.box(970, 130, 220, 150, "grad : gradient_cross_engine", body=(
        "d = |p12 - p10| + |p21 - p01|", "edge_pixel = d >= edge_threshold", "grad_mag = d (debug, unused)",
        "latency 2 clocks"), fill="#fff", stroke=C1S, tsize=11.5, bsize=10.5)
    s.arrow([(900, 205), (970, 205)], "p01,p10,", 904, 190, size=9.5)
    s.text(904, 225, "p12,p21", 9.5)
    s.arrow([(900, 405), (1080, 405), (1080, 280)], "in_valid = b_full", 908, 398, size=10)
    s.text(908, 420, "in_x, in_y = (bx, by)", 10)
    s.arrow([(1190, 180), (1465, 180)], "edge_valid", 1295, 173, size=10.5, color=BUS)
    s.arrow([(1190, 205), (1465, 205)], "edge_pixel", 1295, 198, size=10.5, color=BUS)
    s.arrow([(1190, 230), (1465, 230)], "edge_x[6:0], edge_y[6:0]", 1295, 223, size=10.5, color=BUS)
    s.text(440, 298, "out_x/out_y (g_x, g_y): not used", 9.5, color=GRY)
    # thang kich thuoc anh / latency
    y = 560
    steps = [(160, 360, "128 x 128 pixels", "x, y = 0 .. 127", "16,384 / frame"),
             (430, 630, "126 x 126 Gaussian", "x, y = 1 .. 126", "15,876 / frame"),
             (970, 1190, "124 x 124 edge", "x, y = 2 .. 125", "15,376 / frame")]
    for xa, xb, a1, a2, a3 in steps:
        s.rect(xa, y, xb - xa, 60, "#f3f6fb", C1S, 1, 3)
        s.text((xa + xb) / 2, y + 17, a1, 11.5, "middle", "#111", False, "bold")
        s.text((xa + xb) / 2, y + 33, a2, 10.5, "middle")
        s.text((xa + xb) / 2, y + 49, a3, 10.5, "middle")
    s.arrow([(360, y + 30), (430, y + 30)])
    s.arrow([(630, y + 30), (970, y + 30)])
    s.text(800, y + 24, "cropping: no padding,", 10.5, "middle", "#333", False)
    s.text(800, y + 40, "1 pixel lost per side per 3x3 stage", 10.5, "middle", "#333", False)
    s.text(1210, y + 20, "Register latency (clocks):", 10.5, mono=False, weight="bold")
    s.text(1210, y + 37, "3 + 2 + 3 + 2 = 10", 11)
    s.text(1210, y + 54, "pix_valid -> edge_valid", 10)
    s.save("fig3_08_stage1_pipeline")


# ======================================================================
# Figure 3.9: Gaussian cross engine datapath
# ======================================================================
def fig_gauss():
    s = Svg(1240, 600, "Figure 3.9: Datapath of the Gaussian cross engine",
            "gauss : Convolution_Engine #(DATA_WIDTH = 4, X_WIDTH = 7, Y_WIDTH = 7). Only shifts and additions, "
            "0 multipliers, 0 DSP.")
    s.box(120, 70, 960, 450, "gauss : Convolution_Engine", fill="#fbfbfb", stroke=C1S, tcolor=C1S, tsize=15)
    s.text(380, 105, "Stage 1 (registers enabled by in_valid)", 12, "middle", C1S, False, "bold")
    s.text(820, 105, "Stage 2 (registers enabled by v1)", 12, "middle", C1S, False, "bold")
    s.line([(600, 85), (600, 515)], "#bbb", 1, "6,4")
    ins = [("p10[3:0]", 140), ("p12[3:0]", 175), ("p01[3:0]", 225), ("p21[3:0]", 260), ("p11[3:0]", 315)]
    for n, y in ins:
        s.arrow([(10, y), (120, y)], n, 10, y - 6, size=10.5)
    # cong ngang / doc
    s.op(300, 157, "+")
    s.line([(120, 140), (250, 140), (250, 150), (285, 150)])
    s.line([(120, 175), (250, 175), (250, 165), (285, 165)])
    s.reg(400, 135, 120, 46, "sum_horizontal", "[4:0]")
    s.arrow([(315, 157), (400, 157)], "p10 + p12", 322, 150, size=9.5)
    s.op(300, 242, "+")
    s.line([(120, 225), (250, 225), (250, 235), (285, 235)])
    s.line([(120, 260), (250, 260), (250, 250), (285, 250)])
    s.reg(400, 220, 120, 46, "sum_vertical", "[4:0]")
    s.arrow([(315, 242), (400, 242)], "p01 + p21", 322, 235, size=9.5)
    # tam
    s.box(160, 295, 80, 40, "<< 2", body=(), fill="#fff", stroke="#999", tsize=12, center=True)
    s.text(200, 350, "(wiring)", 9.5, "middle", GRY, False)
    s.line([(120, 315), (160, 315)])
    s.op(300, 315, "+")
    s.arrow([(240, 315), (285, 315)])
    s.arrow([(300, 370), (300, 330)], "4 (rounding)", 306, 365, size=9.5)
    s.reg(400, 292, 120, 46, "center_x4", "[6:0]")
    s.arrow([(315, 315), (400, 315)], "(p11<<2)+4", 322, 308, size=9.5)
    # valid, x, y
    s.arrow([(10, 400), (400, 400)], "in_valid", 10, 393, size=10.5)
    s.reg(400, 380, 120, 40, "v1", None)
    s.arrow([(10, 450), (400, 450)], "in_x[6:0], in_y[6:0]", 10, 443, size=10.5)
    s.reg(400, 430, 120, 46, "x1, y1", "[6:0] each")
    # stage 2
    s.op(680, 200, "+", 18)
    s.arrow([(520, 157), (600, 157), (600, 190), (663, 190)])
    s.arrow([(520, 242), (600, 242), (600, 205), (663, 205)])
    s.op(760, 250, "+", 18)
    s.arrow([(698, 200), (720, 200), (720, 242), (743, 242)])
    s.arrow([(520, 315), (720, 315), (720, 258), (743, 258)])
    s.box(800, 225, 100, 50, ">> 3", sub="bits [6:3]", fill="#fff", stroke="#999", tsize=12, center=True)
    s.arrow([(778, 250), (800, 250)])
    s.text(782, 290, "raw_sum[6:0]", 9.5)
    s.text(782, 304, "0 .. 124", 9.5)
    s.reg(940, 225, 120, 50, "out_pixel", "[3:0]")
    s.arrow([(900, 250), (940, 250)])
    s.reg(940, 380, 120, 40, "out_valid", None)
    s.arrow([(520, 400), (940, 400)])
    s.reg(940, 430, 120, 46, "out_x, out_y", "[6:0] each")
    s.arrow([(520, 453), (940, 453)])
    s.arrow([(1060, 250), (1235, 250)], "out_pixel[3:0]", 1090, 243, size=10.5)
    s.text(1090, 266, "(= g_pixel, 0 .. 15)", 9.5, color=GRY)
    s.arrow([(1060, 400), (1235, 400)], "out_valid (= g_valid)", 1090, 393, size=10.5)
    s.arrow([(1060, 453), (1235, 453)], "out_x, out_y", 1090, 446, size=10.5)
    s.text(1090, 469, "(g_x, g_y: unused)", 9.5, color=GRY)
    s.note(20, 548, [
        "g = (4*p11 + p01 + p10 + p12 + p21 + 4) >> 3 = round(s / 8). Maximum (120 + 4) >> 3 = 15, so the result always "
        "fits in 4 bits and no saturation logic is needed.",
        "Corner pixels p00, p02, p20, p22 are not inputs of the module. Latency 2 clocks; valid, x and y travel through "
        "the same two register stages."], 10.8)
    s.save("fig3_09_gaussian_engine")


# ======================================================================
# Figure 3.10: gradient cross engine datapath
# ======================================================================
def absdiff(s, y, a, b, reg_name):
    """|a - b| = (a >= b) ? a - b : b - a, dung nhu RTL."""
    s.line([(10, y), (150, y), (150, y + 146)])
    # bus b chay len toi y + 22 de cap ngo vao b cho bo so sanh (truoc day ngo vao nay bi treo)
    s.line([(10, y + 40), (175, y + 40)])
    s.line([(175, y + 22), (175, y + 134)])
    s.arrow([(10, y), (60, y)], a + "[3:0]", 10, y - 6, size=10.5)
    s.arrow([(10, y + 40), (60, y + 40)], b + "[3:0]", 10, y + 34, size=10.5)
    s.dot(150, y)
    s.dot(175, y + 40)
    s.dot(150, y + 8)
    s.box(220, y - 2, 90, 34, "a >= b ?", fill="#fff", stroke="#333", tsize=10.5, center=True)
    s.arrow([(150, y + 8), (220, y + 8)])
    s.arrow([(175, y + 22), (220, y + 22)])
    s.op(270, y + 90, "-", 14)
    s.op(270, y + 140, "-", 14)
    s.arrow([(150, y + 84), (256, y + 84)])
    s.arrow([(175, y + 96), (256, y + 96)])
    s.arrow([(175, y + 134), (256, y + 134)])
    s.arrow([(150, y + 146), (256, y + 146)])
    s.dot(150, y + 84)
    s.dot(175, y + 96)
    s.text(290, y + 80, a + " - " + b, 9.5)
    s.text(290, y + 162, b + " - " + a, 9.5)
    s.mux(360, y + 70, 40, 90, "MUX")
    s.arrow([(284, y + 90), (360, y + 90)])
    s.arrow([(284, y + 140), (360, y + 140)])
    s.arrow([(310, y + 15), (380, y + 15), (380, y + 76)])
    s.text(386, y + 50, "sel", 9.5, color=GRY)
    s.text(364, y + 86, "1", 9.5, color=GRY)
    s.text(364, y + 136, "0", 9.5, color=GRY)
    s.reg(450, y + 92, 110, 46, reg_name, "[3:0]")
    s.arrow([(400, y + 115), (450, y + 115)])
    s.text(450, y + 155, "|%s - %s|  0 .. 15" % (a, b), 9.5)


def fig_grad():
    s = Svg(1240, 700, "Figure 3.10: Datapath of the gradient cross engine and threshold comparator",
            "grad : gradient_cross_engine #(DATA_WIDTH = 4, X_WIDTH = 7, Y_WIDTH = 7). Comparators, subtractors and one "
            "adder, 0 multipliers, 0 DSP.")
    s.box(105, 70, 990, 560, "grad : gradient_cross_engine", fill="#fbfbfb", stroke=C1S, tcolor=C1S, tsize=15)
    s.text(340, 118, "Stage 1 (registers enabled by in_valid)", 12, "middle", C1S, False, "bold")
    s.text(840, 118, "Stage 2 (registers enabled by v1)", 12, "middle", C1S, False, "bold")
    s.line([(600, 85), (600, 625)], "#bbb", 1, "6,4")
    absdiff(s, 140, "p12", "p10", "abs_h")
    absdiff(s, 335, "p21", "p01", "abs_v")
    s.op(660, 330, "+", 17)
    s.arrow([(560, 255), (610, 255), (610, 322), (643, 322)])
    s.arrow([(560, 450), (610, 450), (610, 338), (643, 338)])
    s.text(682, 322, "grad[4:0] = d (0 .. 30)", 9.5)
    s.box(740, 350, 120, 40, "d >= T ?", fill="#fff", stroke="#333", tsize=11, center=True)
    s.arrow([(677, 330), (720, 330), (720, 365), (740, 365)])
    s.dot(720, 330)
    s.arrow([(10, 612), (800, 612), (800, 390)], "edge_threshold[4:0] (T, approved value 3)", 10, 606, size=10.5,
            color=GRY, dash="5,3")
    s.reg(930, 345, 130, 50, "edge_pixel", "1-bit")
    s.arrow([(860, 370), (930, 370)])
    s.reg(930, 260, 130, 46, "grad_mag", "[4:0]")
    s.arrow([(720, 330), (720, 283), (930, 283)])
    s.arrow([(10, 530), (450, 530)], "in_valid", 10, 513, size=10.5)
    s.reg(450, 510, 110, 40, "v1", None)
    s.arrow([(10, 578), (450, 578)], "in_x, in_y [6:0]", 10, 563, size=10.5)
    s.reg(450, 560, 110, 40, "x1, y1", None)
    s.reg(930, 430, 130, 40, "out_valid", None)
    s.arrow([(560, 530), (900, 530), (900, 450), (930, 450)])
    s.reg(930, 490, 130, 46, "out_x, out_y", "[6:0] each")
    s.arrow([(560, 580), (910, 580), (910, 513), (930, 513)])
    s.arrow([(1060, 370), (1235, 370)], "edge_pixel", 1100, 363, size=10.5, color=BUS)
    s.arrow([(1060, 283), (1235, 283)], "grad_mag[4:0]", 1100, 276, size=10.5, color=GRY)
    s.text(1100, 299, "(debug, unused)", 9.5, color=GRY)
    s.arrow([(1060, 450), (1235, 450)], "out_valid", 1100, 443, size=10.5, color=BUS)
    s.text(1100, 466, "(= edge_valid)", 9.5, color=GRY)
    s.arrow([(1060, 513), (1235, 513)], "out_x, out_y", 1100, 506, size=10.5, color=BUS)
    s.text(1100, 529, "(= edge_x, edge_y)", 9.5, color=GRY)
    s.note(20, 655, [
        "Absolute values without signed arithmetic, written as in the RTL: abs = (a >= b) ? (a - b) : (b - a). "
        "L1 magnitude d = |Gx| + |Gy| replaces sqrt(Gx^2 + Gy^2).",
        "edge_pixel = (d >= edge_threshold). Latency 2 clocks; valid, x and y travel through the same two register stages."],
        10.8)
    s.save("fig3_10_gradient_engine")


# ======================================================================
# Figure 3.11: integral projection unit
# ======================================================================
def fig_ipu():
    s = Svg(1300, 680, "Figure 3.11: Block diagram of the integral projection unit",
            "ipu : integral_projection_unit #(IMG_WIDTH = 128, IMG_HEIGHT = 128, CNT_WIDTH = 8, X_LAST = 125, Y_FIRST = 2), "
            "inside s2 : stage2_top")
    s.box(130, 70, 960, 560, "ipu : integral_projection_unit", fill="#fbfbfb", stroke=C2S, tcolor=C2S, tsize=15)
    ins = [("in_valid", 130, "(edge_valid)"), ("in_edge", 160, "(edge_pixel, e)"), ("in_x[6:0]", 190, "(edge_x)"),
           ("in_y[6:0]", 220, "(edge_y)")]
    for n, y, c in ins:
        s.arrow([(10, y), (130, y)], n, 10, y - 5, size=10.5)
        s.text(10, y + 11, c, 9, color=GRY)
    s.box(160, 110, 200, 125, "Input decode", body=(
        "e = in_edge (0 or 1)", "row_end = (in_x == 125)", "first_row = (in_y == 2)", "(compare with constants",
        " X_LAST, Y_FIRST)"), stroke=C2S, tsize=12, bsize=10.5)
    # P_H path
    s.text(400, 104, "Horizontal projection P_H", 12.5, color=C2S, mono=False, weight="bold")
    s.op(440, 175, "+")
    s.reg(510, 150, 110, 50, "row_cnt", "[7:0]")
    s.arrow([(455, 175), (510, 175)], "row_sum", 458, 168, size=9.5)
    s.line([(620, 175), (640, 175), (640, 225), (410, 225), (410, 182), (425, 182)])
    s.arrow([(410, 182), (425, 182)])
    s.text(420, 240, "row_cnt <= row_end ? 0 : row_sum", 9.5)
    s.arrow([(360, 168), (425, 168)], "e", 400, 162, size=9.5)
    s.box(700, 130, 200, 130, "P_H [0 .. 127] x 8-bit", body=(
        "write at row end:", "P_H[in_y] <= row_sum", "LUTRAM, no reset", "(rows 2 .. 125 used)"),
          fill=MEM, stroke=MEMS, tsize=12, bsize=10.5)
    s.arrow([(455, 175), (480, 175), (480, 145), (700, 145)])
    s.dot(480, 175)
    s.text(488, 128, "P_H write: row_sum, we = row_end", 9.5)
    s.box(940, 150, 130, 70, "max_ph", body=("reg [7:0]", "if row_sum > max_ph"), fill=REG, stroke=REGS, tsize=12,
          bsize=10, center=True)
    s.line([(680, 145), (680, 118), (920, 118), (920, 185)])
    s.arrow([(920, 185), (940, 185)])
    s.dot(680, 145)
    s.text(905, 112, "row_sum (at row end)", 9.5, "end")
    # P_V path
    s.text(400, 300, "Vertical projection P_V (read-add-write)", 12.5, color=C2S, mono=False, weight="bold")
    s.box(700, 330, 200, 140, "P_V [0 .. 127] x 8-bit", body=(
        "read  pv[in_x] (async)", "write pv[in_x] <= col_sum", "every valid sample", "LUTRAM, no reset"),
          fill=MEM, stroke=MEMS, tsize=12, bsize=10.5)
    s.op(460, 400, "+")
    s.arrow([(700, 440), (440, 440), (440, 415)], "pv[in_x]", 560, 455, size=9.5)
    s.arrow([(360, 395), (445, 395)], "e", 400, 389, size=9.5)
    s.mux(540, 370, 40, 70, "MUX")
    s.text(560, 368, "sel = first_row", 9.5, "middle", GRY)
    s.arrow([(475, 400), (540, 400)])
    s.arrow([(360, 360), (520, 360), (520, 385), (540, 385)], "e (first_row)", 380, 354, size=9.5)
    s.arrow([(580, 405), (700, 405)], "col_sum", 600, 398, size=9.5)
    s.text(470, 492, "col_sum = first_row ? e : pv[in_x] + e", 9.5)
    s.text(470, 506, "(row y = 2 overwrites: no clearing phase)", 9.5, color=GRY, mono=False)
    s.box(940, 370, 130, 70, "max_pv", body=("reg [7:0]", "if col_sum > max_pv"), fill=REG, stroke=REGS, tsize=12,
          bsize=10, center=True)
    s.arrow([(620, 405), (620, 318), (920, 318), (920, 395), (940, 395)])
    s.dot(620, 405)
    s.text(915, 312, "col_sum", 9.5, "end")
    # read ports
    s.text(160, 560, "Read ports for hsd (after frame_end, asynchronous):", 11.5, mono=False, weight="bold")
    s.arrow([(1290, 590), (800, 590), (800, 260)], "rd_row[6:0]", 1130, 583, size=10.5)
    s.arrow([(1290, 610), (820, 610), (820, 470)], "rd_col[6:0]", 1130, 603, size=10.5)
    s.arrow([(900, 245), (1290, 245)], "ph_out[7:0] = P_H[rd_row]", 1100, 238, size=10.5)
    s.arrow([(900, 460), (1290, 460)], "pv_out[7:0] = P_V[rd_col]", 1100, 453, size=10.5)
    s.arrow([(1070, 185), (1290, 185)], "max_ph[7:0]", 1100, 178, size=10.5)
    s.arrow([(1070, 405), (1290, 405)], "max_pv[7:0]", 1100, 398, size=10.5)
    s.text(1100, 618, "(from hsd)", 9.5, color=GRY)
    s.note(20, 655, ["Counts are at most 124 (8 bits). row_cnt, max_ph, max_pv have the async reset; the arrays have no reset "
                     "(initial 0 for simulation only). Two 8-bit incrementers, two 8-bit comparators, 0 DSP."], 10.8)
    s.save("fig3_11_integral_projection")


# ======================================================================
# Figure 3.12: projection example (golden model on one dataset image)
# ======================================================================
def fig_projection_example(dataset):
    sys.path.insert(0, os.path.join(ROOT, "golden_model"))
    import stage1_golden as g1
    import stage2_golden as g2
    name = "tri_03"
    path = os.path.join(dataset, "hex", name + ".hex")
    if not os.path.exists(path):
        print("skip Figure 3.12 (no %s)" % path)
        return
    img = g1.load_hex(path)
    e, f, _ = g2.run(img, 3)
    cls, d = g2.decide(f)
    ph, pv = f["ph"], f["pv"]
    mh, mv = max(ph), max(pv)
    th, tv = max(1, mh >> 3), max(1, mv >> 3)
    k = 3.2   # px / pixel
    s = Svg(1000, 720, "Figure 3.12: Horizontal and vertical integral projections of an edge image",
            "Edge image (T = 3) of test image %s from the bit-accurate golden model (same result as the RTL); "
            "trimming threshold = max >> 3." % name)
    X0, Y0 = 60, 80
    s.add('<g shape-rendering="crispEdges">')
    # anh xam goc nho
    s.rect(X0, Y0, 128 * k, 128 * k, "#000", "#333", 1, 0)
    for y in range(len(e)):
        for x in range(len(e[0])):
            if e[y][x]:
                s.add('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="#fff"/>' % (X0 + x * k, Y0 + y * k, k, k))
    # khung da loc nen
    x0, x1, y0, y1 = d["x0"], d["x1"], d["y0"], d["y1"]
    s.rect(X0 + x0 * k, Y0 + y0 * k, (x1 - x0 + 1) * k, (y1 - y0 + 1) * k, "none", "#e53935", 2, 0, "6,3")
    s.text(X0 + x0 * k + 4, Y0 + y0 * k - 5, "trimmed box x0=%d x1=%d y0=%d y1=%d" % (x0, x1, y0, y1), 10.5,
           color="#e53935")
    # P_H ben phai
    PX = X0 + 128 * k + 20
    sc = 160.0 / mh
    s.line([(PX, Y0), (PX, Y0 + 128 * k)], "#333", 1)
    for y, v in enumerate(ph):
        if v:
            col = C2S if v >= th else "#bbb"
            s.add('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s"/>' % (PX, Y0 + y * k, v * sc, k, col))
    s.line([(PX + th * sc, Y0), (PX + th * sc, Y0 + 128 * k)], "#e53935", 1.2, "4,3")
    s.text(PX + th * sc + 4, Y0 + 128 * k + 14, "thr_h = %d" % th, 10, color="#e53935")
    s.text(PX + mh * sc, Y0 - 6, "max_ph = %d" % mh, 10, "end")
    s.text(PX, Y0 + 128 * k + 30, "P_H[y] (edge pixels per row)", 11, mono=False, weight="bold")
    # P_V ben duoi
    PY = Y0 + 128 * k + 50
    sv = 120.0 / mv
    s.line([(X0, PY), (X0 + 128 * k, PY)], "#333", 1)
    for x, v in enumerate(pv):
        if v:
            col = C2S if v >= tv else "#bbb"
            s.add('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s"/>' % (X0 + x * k, PY, k, v * sv, col))
    s.line([(X0, PY + tv * sv), (X0 + 128 * k, PY + tv * sv)], "#e53935", 1.2, "4,3")
    s.text(X0 + 128 * k + 6, PY + tv * sv + 4, "thr_v = %d" % tv, 10, color="#e53935")
    s.text(X0 + 128 * k + 6, PY + mv * sv, "max_pv = %d" % mv, 10)
    s.text(X0, PY + 140, "P_V[x] (edge pixels per column)", 11, mono=False, weight="bold")
    s.note(PX + 190, Y0 + 20, [
        "green: kept (P >= max >> 3), grey: trimmed",
        "W = %d, H = %d" % (d["w"], d["h"]),
        "r1, r2, r4, r8 = %d, %d, %d, %d" % (d["r1"], d["r2"], d["r4"], d["r8"]),
        "result: %s (label: triangle)" % {1: "001 triangle", 2: "010 circle", 3: "011 square", 4: "100 diamond",
                                          5: "101 octagon", 0: "000 none", 7: "111 uncertain"}[cls],
        "only rows / columns 2 .. 125 carry edges",
        "(124 x 124 valid region)"], 11)
    s.add('</g>')
    s.save("fig3_12_projection_example")


# ======================================================================
# Figure 3.13: multiplierless extent unit
# ======================================================================
def fig_meu():
    s = Svg(1300, 700, "Figure 3.13: Block diagram of the multiplierless extent unit",
            "meu : multiplierless_extent_unit #(IMG_WIDTH = 128, IMG_HEIGHT = 128, X_LAST = 125), inside s2 : stage2_top, "
            "parallel with ipu on the same edge stream")
    s.box(130, 70, 960, 580, "meu : multiplierless_extent_unit", fill="#fbfbfb", stroke=C2S, tcolor=C2S, tsize=15)
    ins = [("in_valid", 130, "(edge_valid)"), ("in_edge", 160, "(edge_pixel, e)"), ("in_x[6:0]", 190, "(edge_x)"),
           ("in_y[6:0]", 220, "(edge_y)")]
    for n, y, c in ins:
        s.arrow([(10, y), (130, y)], n, 10, y - 5, size=10.5)
        s.text(10, y + 11, c, 9, color=GRY)
    s.text(170, 116, "Per-row extent (used by hsd)", 12.5, color=C2S, mono=False, weight="bold")
    s.box(170, 130, 250, 150, "Current-row logic (muxes)", body=(
        "cur_has = row_has | e",
        "cur_l = row_has ? row_l : in_x",
        "cur_r = e ? in_x : row_r",
        "row_end = (in_x == 125)",
    ), stroke=C2S, tsize=12, bsize=10.5, mono_body=True)
    s.reg(470, 135, 110, 40, "row_has", None)
    s.reg(470, 185, 110, 40, "row_l", "[6:0]")
    s.reg(470, 235, 110, 40, "row_r", "[6:0]")
    s.arrow([(420, 205), (470, 205)])
    s.arrow([(420, 155), (470, 155)])
    s.arrow([(420, 255), (470, 255)])
    s.line([(580, 155), (600, 155), (600, 295), (440, 295), (440, 270), (420, 270)])
    s.line([(580, 205), (600, 205)])
    s.line([(580, 255), (600, 255)])
    s.dot(600, 205)
    s.dot(600, 255)
    s.text(445, 310, "feedback; at row end row_has <= 0 (row_l, row_r keep their value)", 9.5)
    s.box(680, 130, 230, 170, "RL, RR, HAS [0 .. 127]", body=(
        "RL[y] 7-bit: first edge x", "RR[y] 7-bit: last edge x", "HAS[y] 1-bit: row has edge", "write at row end, addr in_y:",
        "  RL <= cur_l, RR <= cur_r,", "  HAS <= cur_has", "LUTRAM, no reset"), fill=MEM, stroke=MEMS, tsize=12, bsize=10.5)
    s.arrow([(420, 145), (440, 145), (440, 120), (660, 120), (660, 215), (680, 215)])
    s.text(450, 114, "cur_l, cur_r, cur_has (we = in_valid && row_end)", 9.5)
    s.arrow([(1290, 330), (795, 330), (795, 300)], "rd_row[6:0] (from hsd)", 1080, 323, size=10.5)
    s.arrow([(910, 200), (1290, 200)], "rl_out[6:0] = RL[rd_row]", 1080, 193, size=10.5)
    s.arrow([(910, 230), (1290, 230)], "rr_out[6:0] = RR[rd_row]", 1080, 223, size=10.5)
    s.arrow([(910, 260), (1290, 260)], "has_out = HAS[rd_row]", 1080, 253, size=10.5)
    # global box (debug)
    s.text(170, 395, "Global bounding box and pixel count (debug only, not used by the decision)", 12.5, color=GRY,
           mono=False, weight="bold")
    items = [("x_min", "[6:0]", "if e && in_x < x_min", 170), ("x_max", "[6:0]", "if e && in_x > x_max", 350),
             ("y_min", "[6:0]", "if e && in_y < y_min", 530), ("y_max", "[6:0]", "if e && in_y > y_max", 710),
             ("n_pixels", "[14:0]", "+1 if e", 890)]
    for n, w, c, x in items:
        s.box(x, 420, 160, 80, None, body=(c,), fill="#fff", stroke="#999", bsize=10, dash="5,3", mono_body=True)
        s.reg(x + 25, 460, 110, 32, n, None)
        s.text(x + 80, 512, w, 10, "middle", GRY)
    s.arrow([(1050, 500), (1290, 500)], "x_min .. y_max, n_pixels", 1080, 493, size=10.5, color=GRY, dash="5,3")
    s.text(1080, 516, "unconnected in stage2_top", 9.5, color=GRY, mono=False)
    s.note(170, 560, [
        "Reset values: x_min = y_min = 127, x_max = y_max = 0, n_pixels = 0. Four 7-bit comparators and a 15-bit counter.",
        "A flattening synthesis (such as the Vivado default) can remove these unused outputs.",
        "Width of row y for the decision: min(RR[y], x1) - max(RL[y], x0) + 1, computed in hsd."], 10.8)
    s.note(20, 680, ["Both Stage 2 units receive edge_valid, edge_pixel, edge_x, edge_y in the same clock: parallel shape "
                     "recognition, no handshake, no edge frame buffer."], 10.8)
    s.save("fig3_13_extent_unit")


# ======================================================================
# Figure 3.14: width profiles of ideal shapes
# ======================================================================
def ideal_width(shape, t):
    if shape == "triangle":
        return t
    if shape == "square":
        return 1.0
    if shape == "diamond":
        return 2 * t if t <= 0.5 else 2 * (1 - t)
    if shape == "octagon":
        c = 1 / (2 + math.sqrt(2))       # chieu cao goc vat = 0.293
        if t < c:
            return (math.sqrt(2) - 1) + 2 * t
        if t > 1 - c:
            return (math.sqrt(2) - 1) + 2 * (1 - t)
        return 1.0
    if shape == "circle":
        return 2 * math.sqrt(max(0.0, t * (1 - t)))


def fig_width_profiles():
    s = Svg(1000, 640, "Figure 3.14: Width profiles of the five shapes and the four sampling heights",
            "Ideal shapes, width r/W as a function of the relative height t = (y - y0) / H. Markers: decision thresholds "
            "q/16 of the RTL.")
    X0, Y0, PW, PH = 110, 80, 560, 440
    s.rect(X0, Y0, PW, PH, "#fff", "#333", 1, 0)
    for i in range(0, 11):
        yy = Y0 + PH - PH * i / 10
        s.line([(X0, yy), (X0 + PW, yy)], "#eee", 1)
        s.text(X0 - 8, yy + 4, "%.1f" % (i / 10), 10, "end")
    for i in range(0, 7):
        xx = X0 + PW * i / 6
        s.text(xx, Y0 + PH + 16, "%.1f" % (i / 10), 10, "middle")
    s.text(X0 + PW / 2, Y0 + PH + 36, "relative height t from the top (0 .. 0.6)", 11.5, "middle", mono=False)
    s.add('<text x="%d" y="%d" font-size="11.5" text-anchor="middle" transform="rotate(-90 %d %d)">width r / W</text>'
          % (X0 - 45, Y0 + PH / 2, X0 - 45, Y0 + PH / 2))

    def px(t):
        return X0 + PW * t / 0.6

    def py(v):
        return Y0 + PH - PH * v

    cols = {"triangle": "#d62728", "square": "#1f77b4", "diamond": "#9467bd", "octagon": "#2ca02c", "circle": "#ff7f0e"}
    dash = {"triangle": None, "square": "8,4", "diamond": "2,3", "octagon": "10,3,2,3", "circle": None}
    for sh, c in cols.items():
        pts = [(round(px(t / 600.0 * 0.6 * 1000) if False else px(i / 500.0 * 0.6), 1), round(py(ideal_width(sh, i / 500.0 * 0.6)), 1))
               for i in range(0, 501)]
        d = ' stroke-dasharray="%s"' % dash[sh] if dash[sh] else ""
        s.add('<polyline points="%s" fill="none" stroke="%s" stroke-width="2.4"%s/>'
              % (" ".join("%s,%s" % p for p in pts), c, d))
    # duong lay mau
    samp = [("r1", 1 / 16), ("r2", 1 / 8), ("r4", 1 / 4), ("r8", 1 / 2)]
    for n, t in samp:
        s.line([(px(t), Y0), (px(t), Y0 + PH)], "#555", 1, "4,3")
        s.text(px(t), Y0 - 6, n, 10.5, "middle", weight="bold")
        s.text(px(t), Y0 + PH - 6, "H>>%d" % {1: 4, 2: 3, 4: 2, 8: 1}[int(n[1:])], 9.5, "middle", "#555")
    # nguong
    thr = [("r8", 0.5, 13, "triangle if below"), ("r1", 1 / 16, 11, "square if at/above"),
           ("r2", 1 / 8, 7, "diamond if below"), ("r4", 0.25, 14, "octagon if below")]
    for n, t, q, lab in thr:
        yy = py(q / 16)
        s.line([(px(t) - 14, yy), (px(t) + 14, yy)], "#000", 3)
        s.text(px(t) + 17, yy + 4, "%d/16" % q, 10, weight="bold")
    # chu thich
    LX = X0 + PW + 30
    s.text(LX, Y0 + 10, "Shapes", 12, mono=False, weight="bold")
    for i, (sh, c) in enumerate(cols.items()):
        y = Y0 + 32 + 22 * i
        d = ' stroke-dasharray="%s"' % dash[sh] if dash[sh] else ""
        s.add('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="%s" stroke-width="2.4"%s/>' % (LX, y, LX + 36, y, c, d))
        s.text(LX + 44, y + 4, sh, 11, mono=False)
    s.text(LX, Y0 + 160, "Thresholds (black bars)", 12, mono=False, weight="bold")
    s.lines(LX, Y0 + 182, [
        "1. r8 < 13/16 W  -> 001 triangle",
        "2. r1 >= 11/16 W -> 011 square",
        "3. r2 < 7/16 W   -> 100 diamond",
        "4. r4 < 14/16 W  -> 101 octagon",
        "   otherwise     -> 010 circle"], 10.5, mono=True, step=17)
    s.text(LX, Y0 + 290, "Ideal values (Table 3.11)", 12, mono=False, weight="bold")
    rows = ["shape     r1   r2   r4   r8"]
    for sh in ("triangle", "square", "diamond", "octagon", "circle"):
        rows.append("%-8s %.2f %.2f %.2f %.2f" % (sh, *[ideal_width(sh, t) + 1e-9 for t in (1 / 16, 1 / 8, 1 / 4, 1 / 2)]))
    s.lines(LX, Y0 + 312, rows, 10.5, mono=True, step=16)
    s.note(X0, Y0 + PH + 60, [
        "Triangle t, diamond 2t, circle 2*sqrt(t(1-t)), regular octagon 0.414 + 2t up to t = 0.293. The thresholds were "
        "chosen by grid search on real images,",
        "not from these ideal curves; the circle / octagon margin at r4 (0.87 vs 0.91) is the smallest."], 10.5)
    s.save("fig3_14_width_profiles")


# ======================================================================
# Figure 3.15: hardware shape decision block
# ======================================================================
def fig_hsd():
    s = Svg(1240, 640, "Figure 3.15: Block diagram of the hardware shape decision block",
            "hsd : hardware_shape_decision, inside s2 : stage2_top. Starts on frame_end, reads ipu / meu one "
            "address per clock.")
    s.box(140, 70, 920, 500, "hsd : hardware_shape_decision", fill="#fbfbfb", stroke=C2S, tcolor=C2S, tsize=14)
    # dau vao
    for n, y in [("start (frame_end)", 130), ("max_ph, max_pv (ipu)", 220), ("ph_out, pv_out (ipu)", 255)]:
        s.arrow([(5, y), (170, y)], n, 8, y - 5, size=10.5)
    s.box(170, 100, 200, 60, "Control FSM", sub="7 states (Figure 3.17)", fill=CTL, stroke=CTLS, tsize=12.5)
    s.box(170, 195, 250, 80, "1. Background trimming", body=("thr = max >> 3 (min 1)", "scan rows / cols -> y0 y1 x0 x1"),
          stroke=C2S, tsize=12, bsize=10.5)
    s.box(470, 195, 230, 80, "2. Size / aspect check", body=("W, H < 16      -> 000", "W > 2H, H > 2W -> 111"),
          stroke=C2S, tsize=12, bsize=10.5, mono_body=True)
    s.arrow([(420, 235), (468, 235)])
    # bo lay mau dong co thanh ghi pipeline
    s.box(170, 330, 200, 70, "3a. Sample row", body=("y_smp = y0 + (H >> k) + j", "k = 4,3,2,1; j = 5 rows"),
          stroke=C2S, tsize=12, bsize=10.2)
    s.reg(400, 345, 70, 40, "y_smp_r", None)
    s.arrow([(370, 365), (398, 365)])
    s.box(520, 330, 220, 100, "3b. Row width", body=("width = min(RR, x1)", "      - max(RL, x0) + 1", "r1, r2, r4, r8",
                                                      "  = max over 5 rows"), stroke=C2S, tsize=12, bsize=10.2,
          mono_body=True)
    s.arrow([(5, 470), (630, 470), (630, 432)], "rl_out, rr_out, has_out (meu)", 8, 465, size=10.5)
    s.arrow([(585, 275), (585, 300), (270, 300), (270, 328)], "W, H, y0, y1", 280, 295, size=9.5)
    s.box(780, 195, 250, 120, "4. Decision tree", body=("(r8<<4) <  13W -> 001", "(r1<<4) >= 11W -> 011",
                                                        "(r2<<4) <   7W -> 100", "(r4<<4) <  14W -> 101",
                                                        "otherwise      -> 010"), stroke=C2S, tsize=12, bsize=10.2,
          mono_body=True)
    s.arrow([(740, 380), (905, 380), (905, 317)], "r1 r2 r4 r8", 760, 373, size=9.5)
    s.box(780, 100, 250, 60, "Output registers", body=("shape_class, class_valid, decision_done",), fill=REG,
          stroke=REGS, tsize=12, bsize=10)
    s.arrow([(905, 195), (905, 162)])
    s.arrow([(700, 220), (740, 220), (740, 130), (778, 130)], color=GRY)
    s.text(745, 175, "early exit", 9.5, color=GRY, mono=False)
    for n, y in [("shape_class[2:0]", 115), ("class_valid", 135), ("decision_done", 155)]:
        s.arrow([(1030, y), (1235, y)], n, 1080, y - 4, size=10.5)
    # dia chi doc
    s.text(400, 520, "rd_row = S_SAMPLE ? y_smp_r : (S_HI ? y1 : y0);   rd_col = S_HI ? x1 : x0", 11, color=CTLS)
    s.arrow([(435, 387), (435, 505)], color=CTLS)
    s.arrow([(895, 515), (1235, 515)], "rd_row, rd_col [6:0]", 1070, 508, size=10.5, color=CTLS)
    s.text(1070, 532, "to ipu, meu", 9.5, color=GRY)
    s.note(20, 600, ["y_smp_r: pipeline register between the row-address adder and the RL / RR / HAS read, "
                     "so S_SAMPLE takes 21 clocks (20 reads + 1 fill). Shifts, adders and comparators only, 0 DSP."],
           11)
    s.save("fig3_15_shape_decision")


# ======================================================================
# Figure 3.16: decision tree
# ======================================================================
def diamond(s, cx, cy, w, h, ls, fill="#fff", stroke="#333"):
    s.add('<polygon points="%s,%s %s,%s %s,%s %s,%s" fill="%s" stroke="%s" stroke-width="1.6"/>'
          % (cx, cy - h / 2, cx + w / 2, cy, cx, cy + h / 2, cx - w / 2, cy, fill, stroke))
    for i, l in enumerate(ls):
        s.text(cx, cy - 6 * (len(ls) - 1) + 13 * i + 4, l, 10.5, "middle")


def leaf(s, x, y, code, name, color):
    s.rect(x, y - 20, 170, 40, color, "#333", 1.5, 18)
    s.text(x + 85, y + 5, "%s  %s" % (code, name), 11.5, "middle", "#111", True, "bold")


def fig_decision_tree():
    s = Svg(1000, 1050, "Figure 3.16: Decision tree of the hardware shape decision",
            "Comparators evaluated in this order (first true wins); thresholds are RTL parameters. "
            "Grey: pre-checks of S_IDLE / S_CHECK.")
    nodes = [
        ("max_ph == 0 ?", ["max_ph == 0 ?", "(no edge pixel)"], "000", "none", "#eeeeee", True),
        ("size", ["W < 16 or", "H < 16 ?"], "000", "none", "#eeeeee", True),
        ("aspect", ["W > (H << 1) or", "H > (W << 1) ?"], "111", "uncertain", "#eeeeee", True),
        ("tri", ["(r8 << 4) < 13W ?", "r8/W < 13/16"], "001", "triangle", "#fde0dc", False),
        ("sq", ["(r1 << 4) >= 11W ?", "r1/W >= 11/16"], "011", "square / rect", "#dbe9f7", False),
        ("dia", ["(r2 << 4) < 7W ?", "r2/W < 7/16"], "100", "diamond", "#eadcf5", False),
        ("oct", ["(r4 << 4) < 14W ?", "r4/W < 14/16"], "101", "octagon", "#ddf2dd", False),
    ]
    cx, y = 330, 110
    s.rect(cx - 70, 70, 140, 30, CTL, CTLS, 1.5, 14)
    s.text(cx, 90, "start (frame_end)", 11, "middle", CTLS)
    s.arrow([(cx, 100), (cx, 112)])
    for i, (k, ls, code, name, col, pre) in enumerate(nodes):
        yy = 160 + i * 112 + (50 if i >= 3 else 0)
        diamond(s, cx, yy, 250, 88, ls, "#f4f4f4" if pre else "#fff", "#888" if pre else "#333")
        s.arrow([(cx + 125, yy), (560, yy)], "yes", 470, yy - 6, size=10.5)
        leaf(s, 560, yy, code, name, col)
        if i < len(nodes) - 1:
            gap = 162 if k == "aspect" else 112
            s.arrow([(cx, yy + 44), (cx, yy + gap - 44)], "no", cx + 6, yy + 62, size=10.5)
        if k == "aspect":
            s.text(cx + 20, yy + 80, "row sampling r1, r2, r4, r8 (S_SAMPLE) happens here;", 10, color="#555",
                   mono=False)
            s.text(cx + 20, yy + 94, "trimming (y0, y1, x0, x1, W, H) was done before the size check", 10,
                   color="#555", mono=False)
    last = 160 + (len(nodes) - 1) * 112 + 50
    s.arrow([(cx, last + 44), (cx, last + 90)], "no", cx + 6, last + 66, size=10.5)
    leaf(s, cx - 85, last + 110, "010", "circle", "#ffe8cc")
    s.note(560, 970, ["qW = sum of (W << b) over the bits b of q that are 1:",
                      "13W = (W<<3)+(W<<2)+W, 11W = (W<<3)+(W<<1)+W,",
                      "7W = (W<<2)+(W<<1)+W, 14W = (W<<3)+(W<<2)+(W<<1)."], 10.5)
    s.save("fig3_16_decision_tree")


# ======================================================================
# Figure 3.17: state diagram of the hardware shape decision FSM
# ======================================================================
def fig_hsd_states():
    s = Svg(1400, 600, "Figure 3.17: State diagram of the hardware shape decision FSM",
            "state[2:0] in hardware_shape_decision.v, with the clocks spent in each state.")
    RW, RH = 105, 46
    P = {"IDLE": (140, 200), "LO": (480, 200), "HI": (820, 200), "CHECK": (1160, 200),
         "SAMPLE": (1160, 440), "DECIDE": (820, 440), "DONE": (300, 440)}
    info = {"IDLE": ("S_IDLE", ["wait start", "1 clock"]),
            "LO": ("S_LO", ["find y0, x0", "k1 clocks"]),
            "HI": ("S_HI", ["find y1, x1", "k2 clocks"]),
            "CHECK": ("S_CHECK", ["size, aspect", "1 clock"]),
            "SAMPLE": ("S_SAMPLE", ["20 row reads", "21 clocks"]),
            "DECIDE": ("S_DECIDE", ["decision tree", "1 clock"]),
            "DONE": ("S_DONE", ["hold result", "decision_done"])}
    for k, (n, l) in info.items():
        state_bubble(s, P[k][0], P[k][1], n, l, rw=RW, rh=RH, fill=C2, stroke=C2S)

    def lab(x, y, t, a="middle", c=C2S):
        s.text(x, y, t, 10.5, a, c)
    s.arrow([(140 + RW, 200), (480 - RW, 200)]); lab(310, 190, "start")
    s.arrow([(480 + RW, 200), (820 - RW, 200)]); lab(650, 190, "found")
    s.arrow([(820 + RW, 200), (1160 - RW, 200)]); lab(990, 190, "found")
    s.arrow([(1160, 200 + RH), (1160, 440 - RH)]); lab(1170, 325, "size, aspect OK", "start")
    s.arrow([(1160 - RW, 440), (820 + RW, 440)]); lab(990, 430, "done")
    s.arrow([(820 - RW, 440), (300 + RW, 440)]); lab(560, 430, "class_valid")
    s.arrow([(140, 200 + RH), (140, 360), (220, 410)]); lab(150, 330, "no edge -> 000", "start", BUS)
    s.add('<path d="M%s,%s C%s,%s %s,%s %s,%s" fill="none" stroke="#1a1a1a" stroke-width="1.5" marker-end="url(#arr)"/>'
          % (1100, 200 + RH - 4, 950, 340, 520, 350, 380, 440 - RH + 6))
    lab(700, 318, "too small -> 000, aspect > 2:1 -> 111", c=BUS)
    self_loop(s, 140, 200, "top", "", RW, RH)
    self_loop(s, 480, 200, "top", "", RW, RH)
    self_loop(s, 820, 200, "top", "", RW, RH)
    self_loop(s, 1160, 440, "bottom", "", RW, RH)
    self_loop(s, 300, 440, "bottom", "", RW, RH)
    s.note(40, 565, ["frame_end -> class_valid = 1 + k1 + k2 + 1 + 21 + 1 = 24 + k1 + k2 clocks: 26 .. 71 (mean 40) on the "
                     "40 test images, at most 250 clocks (2.5 us) by simulation."], 11.5)
    s.save("fig3_17_shape_decision_states")


# ======================================================================
# Figure 3.18: design and verification flow
# ======================================================================
def fig_design_flow():
    s = Svg(1100, 860, "Figure 3.18: Design and verification flow",
            "Each RTL block is accepted only after it matches the bit-accurate Python golden model.")
    steps = [
        ("1  Golden model (integer arithmetic)", "Python, same shifts / adds / >>> as the RTL",
         ["golden_model/stage1_golden.py", "golden_model/stage2_golden.py"], CTL, CTLS, None),
        ("2  Evaluate approximations and thresholds", "40 labelled 128 x 128 images, accuracy per setting",
         ["tune_decision.py, select_clean.py", "T = 3, TRIM_SHIFT = 3, Q = 13 / 11 / 7 / 14"], CTL, CTLS, None),
        ("3  Verilog RTL (Verilog-2005)", "one module per file, 0 DSP, no * or / in the datapath",
         ["FSM.v ... traffic_sign_top.v", "(Figure 3.19, Table 3.17)"], C1, C1S, None),
        ("4  Block-level self-checking testbenches", "RTL output compared with golden vectors, PASS / FAIL",
         ["gen_vectors.py, gen_stage2_vectors.py", "golden_model/vectors/*.txt -> Test*.v"], C2, C2S, None),
        ("5  System simulation on labelled images", "traffic_sign_top vs golden class for every image",
         ["gen_dataset_expected.py -> tb_expected.txt", "TestTrafficSignTop: 34 / 40, 40 / 40 bit-exact"], C2, C2S, None),
        ("6  Vivado synthesis and implementation", "utilisation (LUT, FF, BRAM, DSP), timing at 100 MHz, power",
         ["xc7k70tfbv676-1", "roadmap item 10 (not yet run)"], MEM, MEMS, "6,4"),
    ]
    X, W, H, G = 90, 520, 86, 38
    y = 80
    ys = []
    for i, (t, sub, side, f, st, dash) in enumerate(steps):
        s.rect(X, y, W, H, f, st, 1.8, 6, dash)
        s.text(X + 16, y + 30, t, 15, mono=False, weight="bold", color="#111")
        s.text(X + 16, y + 56, sub, 12, mono=False, color="#333")
        # cot ben phai: file / ket qua
        s.rect(X + W + 70, y + 10, 340, H - 20, "#fafafa", "#aaa", 1, 3, dash)
        s.lines(X + W + 82, y + 36, side, 11.5, "#222", True, 20)
        s.arrow([(X + W, y + H / 2), (X + W + 68, y + H / 2)], color=GRY, sw=1.2, dash="4,3")
        if i < len(steps) - 1:
            s.arrow([(X + W / 2, y + H), (X + W / 2, y + H + G - 2)])
        ys.append(y)
        y += H + G
    # vong lap phan hoi
    def back(i_from, i_to, xoff, label):
        y1 = ys[i_from] + H / 2
        y2 = ys[i_to] + H / 2
        s.arrow([(X, y1), (X - xoff, y1), (X - xoff, y2), (X - 2, y2)], color=BUS, sw=1.4)
        s.add('<text x="%s" y="%s" font-size="11" fill="%s" text-anchor="middle" transform="rotate(-90 %s %s)">%s</text>'
              % (X - xoff - 6, (y1 + y2) / 2, BUS, X - xoff - 6, (y1 + y2) / 2, esc(label)))
    back(1, 0, 28, "change approximation")
    back(3, 2, 28, "mismatch: fix RTL")
    back(4, 1, 62, "accuracy too low: retune")
    s.note(90, ys[-1] + H + 36, [
        "Solid boxes: done and simulated (Icarus Verilog in this repository, XSim 2024.2 on the author's PC). "
        "Dashed: planned, no Vivado report yet.",
        "Red arrows: iteration paths used during the design (an approximation or threshold is changed only in "
        "the golden model first, then the RTL is updated and re-checked)."], 11.5)
    s.save("fig3_18_design_flow")


# ======================================================================
# Figure 3.19: RTL hierarchy (ve tu RTL, khong phai anh chup Vivado)
# ======================================================================
def fig_rtl_hierarchy():
    tree = [
        (0, "traffic_sign_top", "traffic_sign_top", "traffic_sign_top.v", "top"),
        (1, "s1", "stage1_top", "stage1_top.v", "s1"),
        (2, "fsm", "accelerator_fsm", "FSM.v", "ctl"),
        (2, "bram", "image_bram", "image_bram.v", "mem"),
        (2, "edges", "stage1_edge_pipeline", "stage1_edge_pipeline.v", "s1"),
        (3, "win_gauss", "LBuffer_WinGen #(IMG_WIDTH=128)", "LBuffer_WinGen.v", "s1"),
        (4, "line_buffer_pool", "line_buffer_pool", "Line Buffer.v", "s1"),
        (5, "lb1_inst", "line_buffer_ram #(DEPTH=128)", "Line Buffer.v", "mem"),
        (5, "lb0_inst", "line_buffer_ram #(DEPTH=128)", "Line Buffer.v", "mem"),
        (4, "window_generator_3x3", "window_generator_3x3", "Window_Gen.v", "s1"),
        (3, "gauss", "Convolution_Engine", "Convolution_Engine.v", "s1"),
        (3, "win_grad", "LBuffer_WinGen #(IMG_WIDTH=126)", "LBuffer_WinGen.v", "s1"),
        (4, "line_buffer_pool", "line_buffer_pool", "Line Buffer.v", "s1"),
        (5, "lb1_inst", "line_buffer_ram #(DEPTH=126)", "Line Buffer.v", "mem"),
        (5, "lb0_inst", "line_buffer_ram #(DEPTH=126)", "Line Buffer.v", "mem"),
        (4, "window_generator_3x3", "window_generator_3x3", "Window_Gen.v", "s1"),
        (3, "grad", "gradient_cross_engine", "gradient_cross_engine.v", "s1"),
        (1, "s2", "stage2_top", "stage2_top.v", "s2"),
        (2, "ipu", "integral_projection_unit", "integral_projection_unit.v", "s2"),
        (2, "meu", "multiplierless_extent_unit", "multiplierless_extent_unit.v", "s2"),
        (2, "hsd", "hardware_shape_decision", "hardware_shape_decision.v", "s2"),
    ]
    col = {"top": ("#f2f2f2", "#333"), "s1": (C1, C1S), "s2": (C2, C2S), "ctl": (CTL, CTLS), "mem": (MEM, MEMS)}
    RH, IND, X0, Y0 = 30, 34, 50, 90
    s = Svg(1060, Y0 + len(tree) * RH + 110, "Figure 3.19: RTL hierarchy of the design",
            "Drawn from the RTL source (instance : module #(overridden parameters), file); "
            "same tree as the Vivado elaborated-design hierarchy.")
    last_at = {}
    for i, (lv, inst, mod, fn, k) in enumerate(tree):
        y = Y0 + i * RH
        x = X0 + lv * IND
        if lv > 0:
            py = last_at[lv - 1]
            s.line([(x - IND + 10, py + 11), (x - IND + 10, y), (x - 2, y)], "#888", 1.2)
        f, st = col[k]
        label = mod if inst == mod and lv == 0 else "%s : %s" % (inst, mod)
        wbox = 9.0 * len(label) + 20
        s.rect(x, y - 11, wbox, 22, f, st, 1.3, 3)
        s.text(x + 8, y + 4, label, 12.5, color="#111", weight="bold" if lv <= 1 else "normal")
        s.text(720, y + 4, fn, 11.5, color=GRY)
        last_at[lv] = y
        for d in list(last_at):
            if d > lv:
                del last_at[d]
    s.text(720, Y0 - 22, "file", 11.5, mono=False, weight="bold", color=GRY)
    yb = Y0 + len(tree) * RH + 6
    s.note(50, yb, [
        "15 module types, 21 instances; 2 x LBuffer_WinGen (IMG_WIDTH 128 for the Gaussian window, 126 for the gradient window), "
        "each with 2 x line_buffer_ram.",
        "No multiplier, divider or DSP primitive in any module. Colours: blue Stage 1, green Stage 2, "
        "purple status management (master FSM), yellow memory.",
        "Note: this figure is drawn from the RTL; it can be replaced by a screenshot of the Vivado Sources / "
        "elaborated-design hierarchy once the Vivado project is synthesised."], 11.2)
    s.save("fig3_19_rtl_hierarchy")


# ======================================================================
# Figure 3.20 .. 3.32: ky hieu module (cong vao / ra, tham so)
# ======================================================================
def symbol(fname, title, subtitle, mod, inst, params, ins, outs, body=(), inner=(), notes=(), fill=C1, stroke=C1S,
           bw=520, pitch=27):
    n = max(len(ins), len(outs))
    hp = 34 + 17 * len(params)          # vung tieu de + tham so
    bh = hp + n * pitch + 20
    if inner:
        bh = max(bh, hp + 34 * len(inner) + 40)
    W = bw + 2 * 230
    H = 80 + bh + 42 + 18 * len(notes) + 14
    s = Svg(W, H, title, subtitle)
    X, Y = 230, 80
    s.rect(X, Y, bw, bh, fill, stroke, 2, 6)
    s.text(X + bw / 2, Y + 24, mod, 16, "middle", "#111", True, "bold")
    for i, p in enumerate(params):
        s.text(X + bw / 2, Y + 44 + 17 * i, p, 11, "middle", INST)
    s.line([(X, Y + hp + 4), (X + bw, Y + hp + 4)], stroke, 1)
    s.text(X + bw / 2, Y - 8, "instance: " + inst, 12, "middle", INST)

    def ports(lst, left):
        y0 = Y + hp + 4 + (bh - hp - 4 - len(lst) * pitch) / 2 + pitch / 2
        for i, pt in enumerate(lst):
            if pt is None:
                continue
            name, width = pt[0], pt[1]
            desc = pt[2] if len(pt) > 2 else ""
            y = y0 + i * pitch
            clk = name == "clk"
            if left:
                s.arrow([(X - 120, y), (X - 2, y)], color=BUS if width else "#1a1a1a", sw=2.2 if width else 1.4)
                if clk:
                    s.add('<polyline points="%s,%s %s,%s %s,%s" fill="none" stroke="#333" stroke-width="1.3"/>'
                          % (X, y - 6, X + 8, y, X, y + 6))
                s.text(X + (14 if clk else 8), y + 4, name, 12, "start", "#111")
                if width:
                    s.text(X - 60, y - 5, width, 10.5, "middle", BUS)
                if desc:
                    s.text(X - 126, y + 4, desc, 10.5, "end", GRY, False)
            else:
                s.arrow([(X + bw, y), (X + bw + 118, y)], color=BUS if width else "#1a1a1a", sw=2.2 if width else 1.4)
                s.text(X + bw - 8, y + 4, name, 12, "end", "#111")
                if width:
                    s.text(X + bw + 60, y - 5, width, 10.5, "middle", BUS)
                if desc:
                    s.text(X + bw + 126, y + 4, desc, 10.5, "start", GRY, False)
    ports(ins, True)
    ports(outs, False)
    cx = X + bw / 2
    if inner:
        iw = bw - 2 * 150
        yy = Y + hp + 22
        for t, sub, f, st in inner:
            s.rect(cx - iw / 2, yy, iw, 28, f, st, 1.2, 3)
            s.text(cx, yy + 13, t, 11, "middle", "#111", True, "bold")
            s.text(cx, yy + 24, sub, 9, "middle", INST, True)
            yy += 34
    else:
        yy = Y + hp + 4 + (bh - hp - len(body) * 16) / 2 + 8
        for i, b in enumerate(body):
            s.text(cx, yy + i * 16, b, 11, "middle", "#555", False, italic=True)
    s.note(40, Y + bh + 42, notes, 11.3)
    s.save(fname)


def fig_sym_fsm():
    symbol("fig3_20_sym_accelerator_fsm", "Figure 3.20: accelerator_fsm block (status management, master FSM)",
           "Module symbol with ports and parameters (FSM.v).", "accelerator_fsm", "s1.fsm",
           ["#(IMG_WIDTH = 128, IMG_HEIGHT = 128)", "X_WIDTH = Y_WIDTH = 7, ADDR_WIDTH = 14"],
           [("clk", ""), ("reset", "", "async, active high"), None, ("edge_last", "", "last edge pixel")],
           [("rd_en", "", "BRAM read enable"), ("rd_addr", "[13:0]", "= {y_cnt, x_cnt}"), ("x_cnt", "[6:0]"),
            ("y_cnt", "[6:0]"), ("pix_valid", ""), ("frame_end", "", "1-clock pulse"), ("acc_busy", ""),
            ("acc_done", "")],
           body=["IDLE -> PREFILL -> COMPUTE", "-> FLUSH -> DONE", "coordinate counters (x, y)"],
           notes=["Starts automatically after reset, processes one frame and stays in DONE (Figure 3.3).",
                  "PREFILL 256 + COMPUTE 16,128 read clocks; FLUSH waits for edge_last, then frame_end (11 clocks)."],
           fill=CTL, stroke=CTLS)


def fig_sym_bram():
    symbol("fig3_21_sym_image_bram", "Figure 3.21: image_bram block", "Module symbol (image_bram.v).",
           "image_bram", "s1.bram",
           ["#(DATA_WIDTH = 4, DEPTH = 16384,", "INIT_FILE = \"Test.hex\", ADDR_WIDTH = 14)"],
           [("clk", ""), ("rd_en", ""), ("rd_addr", "[13:0]")],
           [("rd_data", "[3:0]", "1-clock read latency")],
           body=["16,384 x 4-bit ROM", "($readmemh INIT_FILE)", "infers block RAM"],
           notes=["Synchronous read: rd_data is valid one clock after rd_en / rd_addr.",
                  "Holds one 128 x 128, 4-bit grayscale image, raster order (address = y * 128 + x = {y, x})."],
           fill=MEM, stroke=MEMS, bw=460)


def fig_sym_lbuf():
    symbol("fig3_22_sym_line_buffer_pool", "Figure 3.22: line_buffer_pool block", "Module symbol (Line Buffer.v).",
           "line_buffer_pool", "win_gauss.line_buffer_pool, win_grad.line_buffer_pool",
           ["#(DATA_WIDTH = 4, IMG_WIDTH = 128 | 126)"],
           [("clk", ""), ("rst", ""), ("in_valid", ""), ("in_pixel", "[3:0]")],
           [("out_valid", ""), ("lb0_pixel", "[3:0]", "row i-2"), ("lb1_pixel", "[3:0]", "row i-1"),
            ("lb2_pixel", "[3:0]", "row i")],
           inner=[("lb1_inst", "line_buffer_ram #(DEPTH=IMG_WIDTH)", MEM, MEMS),
                  ("lb0_inst", "line_buffer_ram #(DEPTH=IMG_WIDTH)", MEM, MEMS),
                  ("column pointer ptr", "0 .. IMG_WIDTH-1", REG, REGS)],
           notes=["Two row memories (lb1 -> lb0 cascade) give three column-aligned rows; latency 2 clocks "
                  "(out_valid = in_valid delayed by 2).",
                  "Used twice: IMG_WIDTH = 128 (Gaussian window) and 126 (gradient window)."], bw=560)


def fig_sym_lbwg():
    symbol("fig3_23_sym_LBuffer_WinGen", "Figure 3.23: LBuffer_WinGen block", "Module symbol (LBuffer_WinGen.v).",
           "LBuffer_WinGen", "edges.win_gauss (IMG_WIDTH=128), edges.win_grad (IMG_WIDTH=126)",
           ["#(DATA_WIDTH = 4, IMG_WIDTH = 128 | 126)"],
           [("clk", ""), ("reset", ""), ("in_valid", ""), ("in_pixel", "[3:0]")],
           [("p00 p01 p02", "3x[3:0]"), ("p10 p11 p12", "3x[3:0]"), ("p20 p21 p22", "3x[3:0]"),
            ("win_valid", "", "= in_valid + 3")],
           inner=[("line_buffer_pool", "line_buffer_pool (Figure 3.22)", C1, C1S),
                  ("window_generator_3x3", "window_generator_3x3 (shift registers)", C1, C1S)],
           notes=["3x3 window over the stream: 2 row memories + 3x3 shift register grid; latency 3 clocks.",
                  "p11 is the centre pixel, p01 / p21 above / below, p10 / p12 left / right."], bw=600)


def fig_sym_gauss():
    symbol("fig3_24_sym_Convolution_Engine", "Figure 3.24: Convolution_Engine block (Gaussian cross)",
           "Module symbol (Convolution_Engine.v).", "Convolution_Engine", "edges.gauss",
           ["#(DATA_WIDTH = 4, X_WIDTH = 7, Y_WIDTH = 7)"],
           [("clk", ""), ("reset", ""), ("in_valid", ""), ("in_x", "[6:0]"), ("in_y", "[6:0]"), ("p01", "[3:0]"),
            ("p10", "[3:0]"), ("p11", "[3:0]"), ("p12", "[3:0]"), ("p21", "[3:0]")],
           [("out_valid", ""), ("out_x", "[6:0]"), ("out_y", "[6:0]"), ("out_pixel", "[3:0]")],
           body=["s = (p11 << 2) + p01 + p10 + p12 + p21", "out = (s + 4) >> 3  (max 15, no saturation)",
                 "approximate multiplierless", "convolution engine"],
           notes=["Shift-and-add only (0 DSP); 2 pipeline registers, latency 2 clocks; x / y carried with the data.",
                  "Cross mask [0 1 0; 1 4 1; 0 1 0] / 8 with rounding (Figure 3.9)."], bw=520)


def fig_sym_grad():
    symbol("fig3_25_sym_gradient_cross_engine", "Figure 3.25: gradient_cross_engine block",
           "Module symbol (gradient_cross_engine.v).", "gradient_cross_engine", "edges.grad",
           ["#(DATA_WIDTH = 4, X_WIDTH = 7, Y_WIDTH = 7)"],
           [("clk", ""), ("reset", ""), ("in_valid", ""), ("in_x", "[6:0]"), ("in_y", "[6:0]"), ("p01", "[3:0]"),
            ("p10", "[3:0]"), ("p12", "[3:0]"), ("p21", "[3:0]"), ("edge_threshold", "[4:0]", "T = 3")],
           [("out_valid", ""), ("out_x", "[6:0]"), ("out_y", "[6:0]"), ("grad_mag", "[4:0]", "debug"),
            ("edge_pixel", "", "1-bit")],
           body=["g = |p12 - p10| + |p21 - p01|", "edge_pixel = (g >= edge_threshold)"],
           notes=["Subtract, negate (absolute value), add and compare only; latency 2 clocks (Figure 3.10).",
                  "grad_mag is kept for the testbench; only edge_pixel goes to Stage 2."], bw=520)


def fig_sym_edges():
    symbol("fig3_26_sym_stage1_edge_pipeline", "Figure 3.26: stage1_edge_pipeline block",
           "Module symbol with its sub-instances (stage1_edge_pipeline.v).", "stage1_edge_pipeline", "s1.edges",
           ["#(DATA_WIDTH = 4, IMG_WIDTH = 128, IMG_HEIGHT = 128)", "localparam G_WIDTH = 126, G_HEIGHT = 126"],
           [("clk", ""), ("reset", ""), ("in_valid", ""), ("in_pixel", "[3:0]"), ("edge_threshold", "[4:0]")],
           [("edge_valid", ""), ("edge_pixel", ""), ("edge_x", "[6:0]", "2 .. 125"), ("edge_y", "[6:0]", "2 .. 125")],
           inner=[("win_gauss", "LBuffer_WinGen #(IMG_WIDTH=128)", C1, C1S),
                  ("gauss", "Convolution_Engine", C1, C1S),
                  ("win_grad", "LBuffer_WinGen #(IMG_WIDTH=126)", C1, C1S),
                  ("grad", "gradient_cross_engine", C1, C1S),
                  ("ax/ay, bx/by", "coordinate counters (x, y)", REG, REGS)],
           notes=["Window, Gaussian, window, gradient in series; border windows are dropped (a_full, b_full), "
                  "so edges cover the 124 x 124 valid region.",
                  "Latency in_valid -> edge_valid = 10 clocks (window 3 + Gaussian 2 + window 3 + gradient 2)."],
           bw=620)


def fig_sym_s1():
    symbol("fig3_27_sym_stage1_top", "Figure 3.27: stage1_top block", "Module symbol with its sub-instances "
           "(stage1_top.v).", "stage1_top", "s1",
           ["#(DATA_WIDTH = 4, IMG_WIDTH = 128, IMG_HEIGHT = 128,", "INIT_FILE = \"Test.hex\")"],
           [("clk", ""), ("reset", ""), ("edge_threshold", "[4:0]")],
           [("edge_valid", ""), ("edge_pixel", ""), ("edge_x", "[6:0]"), ("edge_y", "[6:0]"),
            ("frame_end", ""), ("acc_busy", ""), ("acc_done", "")],
           inner=[("fsm", "accelerator_fsm (status management)", CTL, CTLS),
                  ("bram", "image_bram", MEM, MEMS),
                  ("edges", "stage1_edge_pipeline", C1, C1S),
                  ("edge_last", "(edge_x, edge_y) == (125, 125)", REG, REGS)],
           notes=["fsm reads bram one pixel per clock (rd_en, rd_addr); pix_valid and the pixel enter edges; "
                  "edge_last tells fsm that the last edge pixel has left the pipeline.",
                  "frame_end at clock 16,396 after reset release (first edge_valid at clock 528)."], bw=620)


def fig_sym_ipu():
    symbol("fig3_28_sym_integral_projection_unit", "Figure 3.28: integral_projection_unit block",
           "Module symbol (integral_projection_unit.v).", "integral_projection_unit", "s2.ipu",
           ["#(IMG_WIDTH = 128, IMG_HEIGHT = 128, CNT_WIDTH = 8,", "X_LAST = 125, Y_FIRST = 2)"],
           [("clk", ""), ("reset", ""), ("in_valid", ""), ("in_edge", ""), ("in_x", "[6:0]"), ("in_y", "[6:0]"),
            None, ("rd_row", "[6:0]", "from hsd"), ("rd_col", "[6:0]", "from hsd")],
           [("max_ph", "[7:0]"), ("max_pv", "[7:0]"), ("ph_out", "[7:0]", "P_H[rd_row]"),
            ("pv_out", "[7:0]", "P_V[rd_col]")],
           body=["P_H[y]: edge pixels in row y", "P_V[x]: edge pixels in column x",
                 "running max_ph, max_pv", "(adders and comparators only)"],
           notes=["One pass over the edge stream, no frame buffer; ph_out / pv_out are asynchronous reads "
                  "used by the hardware shape decision after frame_end.",
                  "Runs in parallel with multiplierless_extent_unit on the same stream (Figure 3.11)."], bw=520)


def fig_sym_meu():
    symbol("fig3_29_sym_multiplierless_extent_unit", "Figure 3.29: multiplierless_extent_unit block",
           "Module symbol (multiplierless_extent_unit.v).", "multiplierless_extent_unit", "s2.meu",
           ["#(IMG_WIDTH = 128, IMG_HEIGHT = 128, N_WIDTH = 15,", "X_LAST = 125)"],
           [("clk", ""), ("reset", ""), ("in_valid", ""), ("in_edge", ""), ("in_x", "[6:0]"), ("in_y", "[6:0]"),
            None, ("rd_row", "[6:0]", "from hsd")],
           [("rl_out", "[6:0]", "RL[rd_row]"), ("rr_out", "[6:0]", "RR[rd_row]"), ("has_out", "", "HAS[rd_row]"),
            None, ("x_min", "[6:0]", "debug"), ("x_max", "[6:0]", "debug"), ("y_min", "[6:0]", "debug"),
            ("y_max", "[6:0]", "debug"), ("n_pixels", "[14:0]", "debug")],
           body=["per row y: RL = leftmost edge x,", "RR = rightmost edge x, HAS = any edge",
                 "global extent + pixel count", "(comparators and counter only)"],
           notes=["RL / RR / HAS feed the row-width measurement of the decision; x_min .. y_max and n_pixels are "
                  "kept for debugging only.",
                  "Multiplierless: width = RR - RL + 1 is formed later by subtraction (Figure 3.13)."], bw=520)


def fig_sym_hsd():
    symbol("fig3_30_sym_hardware_shape_decision", "Figure 3.30: hardware_shape_decision block",
           "Module symbol (hardware_shape_decision.v).", "hardware_shape_decision", "s2.hsd",
           ["#(TRIM_SHIFT = 3, MIN_SIZE = 16,", "Q_MID = 13, Q_TOP = 11, Q_DIA = 7, Q_OCT = 14)"],
           [("clk", ""), ("reset", ""), ("start", "", "frame_end"), ("max_ph", "[7:0]"), ("max_pv", "[7:0]"),
            ("ph_out", "[7:0]"), ("pv_out", "[7:0]"), ("rl_out", "[6:0]"), ("rr_out", "[6:0]"), ("has_out", "")],
           [("rd_row", "[6:0]"), ("rd_col", "[6:0]"), None, ("shape_class", "[2:0]"), ("class_valid", ""),
            ("decision_done", "")],
           body=["7-state FSM", "(Figures 3.15 to 3.17)"],
           notes=["frame_end -> class_valid: 24 + k1 + k2 clocks (26 .. 71, mean 40 on the 40 test images; "
                  "at most 250)."], fill=C2, stroke=C2S, bw=500)


def fig_sym_s2():
    symbol("fig3_31_sym_stage2_top", "Figure 3.31: stage2_top block", "Module symbol with its sub-instances "
           "(stage2_top.v).", "stage2_top", "s2",
           ["#(IMG_WIDTH = 128, IMG_HEIGHT = 128)", "localparam CNT_WIDTH = 8"],
           [("clk", ""), ("reset", ""), ("edge_valid", ""), ("edge_pixel", ""), ("edge_x", "[6:0]"),
            ("edge_y", "[6:0]"), ("frame_end", "")],
           [("shape_class", "[2:0]"), ("class_valid", ""), ("decision_done", "")],
           inner=[("ipu", "integral_projection_unit", C2, C2S),
                  ("meu", "multiplierless_extent_unit", C2, C2S),
                  ("hsd", "hardware_shape_decision", C2, C2S)],
           notes=["ipu and meu take the same edge stream in parallel (parallel shape recognition); "
                  "hsd starts on frame_end and reads them through rd_row / rd_col.",
                  "No edge-frame storage: only P_H, P_V (2 x 128 x 8 bit) and RL, RR, HAS (128 x 15 bit)."],
           fill=C2, stroke=C2S, bw=600)


def fig_sym_top():
    symbol("fig3_32_sym_traffic_sign_top", "Figure 3.32: traffic_sign_top block (system top)",
           "Module symbol with its sub-instances (traffic_sign_top.v).", "traffic_sign_top", "(top)",
           ["#(DATA_WIDTH = 4, IMG_WIDTH = 128, IMG_HEIGHT = 128,", "INIT_FILE = \"Test.hex\")"],
           [("clk", ""), ("reset", ""), ("edge_threshold", "[4:0]")],
           [("shape_class", "[2:0]"), ("class_valid", ""), ("decision_done", ""), ("acc_busy", "")],
           inner=[("s1", "stage1_top", C1, C1S), ("s2", "stage2_top", C2, C2S)],
           notes=["Reset -> class_valid: 16,422 .. 16,467 clocks (mean 16,436), about 164 us at 100 MHz."],
           fill="#f2f2f2", stroke="#333", bw=560)


# ======================================================================
# Figure 3.33: vai tro golden model trong quy trinh
# ======================================================================
def fig_golden_use():
    s = Svg(1300, 760, "Figure 3.33: Use of the golden model in the design flow",
            "Scripts in golden_model/ (Python, standard library only) and the files they give to the Verilog "
            "testbenches.")
    # cot 1: dau vao
    s.box(30, 90, 230, 90, "Test.hex", None, ["synthetic 128 x 128 image", "(block-level vectors)"], MEM, MEMS)
    s.box(30, 330, 230, 110, "dataset/ (local only)", None, ["hex/*.hex: 40 images", "labels.txt",
                                                            "(not committed)"], MEM, MEMS)
    # cot 2: loi golden model
    s.box(340, 230, 290, 150, "Bit-accurate golden model", None,
          ["stage1_golden.py", "  Gaussian, gradient, threshold", "stage2_golden.py",
           "  projections, extents, decide()", "  DECISION_PARAMS = RTL params"], CTL, CTLS, mono_body=True)
    s.box(340, 430, 290, 80, "Design-space experiments", None, ["tune_decision.py (thresholds)",
                                                                 "select_clean.py (test set)"], CTL, CTLS,
          mono_body=True)
    s.box(340, 570, 290, 80, "Self-tests (unittest)", None, ["test_stage1_golden.py", "test_stage2_golden.py"],
          CTL, CTLS, mono_body=True)
    # cot 3: script sinh vector
    gens = [("gen_vectors.py", ["vectors/gauss_vectors.txt", "vectors/grad_vectors.txt",
                                "vectors/test_gauss.txt", "vectors/test_grad.txt", "vectors/test_edge.txt"], 90),
            ("gen_stage2_vectors.py", ["vectors/s2_edges.txt", "vectors/s2_features.txt"], 280),
            ("gen_dataset_expected.py", ["dataset/tb_expected.txt"], 410)]
    tbs = [["TestConvolutionEngine", "TestGradientEngine", "TestEdgePipeline", "TestStage1Top"],
           ["TestIntegralProjection", "TestExtentUnit", "TestShapeDecision"],
           ["TestTrafficSignTop (40 images)"]]
    for (g, files, y), tb in zip(gens, tbs):
        h = 34 + 17 * len(files)
        s.box(700, y, 300, h, g, None, files, C1, C1S, tsize=12.5, bsize=10.5, mono_body=True)
        th = 26 + 17 * len(tb)
        s.box(1060, y, 210, th, "RTL testbench", None, tb, C2, C2S, tsize=12, bsize=10.5, mono_body=True)
        s.arrow([(1000, y + 24), (1058, y + 24)], color=BUS, sw=1.8)
        s.arrow([(630, 305), (665, 305), (665, y + 24), (698, y + 24)], color="#1a1a1a", sw=1.3)
    s.arrow([(260, 135), (300, 135), (300, 280), (338, 280)])
    s.arrow([(260, 385), (300, 385), (300, 340), (338, 340)])
    s.arrow([(260, 410), (320, 410), (320, 470), (338, 470)])
    s.arrow([(485, 428), (485, 382)])
    s.text(495, 412, "calls", 10.5, color=GRY, mono=False)
    s.arrow([(630, 610), (650, 610), (650, 360), (632, 360)], color=GRY, dash="4,3")
    s.text(640, 630, "checks", 10.5, "middle", GRY, False)
    s.box(700, 560, 570, 100, "Result in each testbench", None,
          ["RTL output == golden value for every pixel / feature / class -> PASS, else FAIL with the first mismatch",
           "System level: accuracy vs label (34 / 40) and bit-exactness vs golden class (40 / 40)",
           "Thresholds chosen in tune_decision.py are copied to the RTL parameters (Q_MID, Q_TOP, Q_DIA, Q_OCT)"],
          "#fafafa", "#999", tsize=12.5, bsize=11)
    s.arrow([(1165, 470), (1165, 558)], color=GRY)
    s.note(30, 710, ["Every approximation (4-bit pixels, cross masks, >>> 3, shift-add thresholds) is measured in the "
                     "golden model before it goes into the RTL; the RTL is then required to match it bit for bit."],
           11.5)
    s.save("fig3_33_golden_model_use")


# ======================================================================
# Figure 3.34: vi du anh test (128 x 128, 4-bit)
# ======================================================================
def png_gray(img):
    """PNG xam 8-bit tu anh 4-bit (chi dung zlib / struct / base64)."""
    import base64
    import struct
    import zlib
    h, w = len(img), len(img[0])
    raw = b"".join(b"\x00" + bytes(v * 17 for v in row) for row in img)

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    data = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 0, 0, 0, 0)) +
            chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))
    return "data:image/png;base64," + base64.b64encode(data).decode("ascii")


def fig_test_images(dataset):
    sys.path.insert(0, os.path.join(ROOT, "golden_model"))
    import stage1_golden as g1
    names = ["tri_01", "tri_03", "cir_01", "cir_04", "sq_01", "sq_05", "dia_01", "dia_02", "oct_01", "oct_02"]
    paths = [os.path.join(dataset, "hex", n + ".hex") for n in names]
    if not all(os.path.exists(p) for p in paths):
        print("skip Figure 3.34 (dataset not found in %s)" % dataset)
        return
    exp = {}
    ep = os.path.join(dataset, "tb_expected.txt")
    if os.path.exists(ep):
        for ln in open(ep):
            f = ln.split()
            if len(f) >= 3:
                exp[f[0]] = (int(f[1]), int(f[2]))
    cname = {0: "000 none", 1: "001 triangle", 2: "010 circle", 3: "011 square", 4: "100 diamond",
             5: "101 octagon", 7: "111 uncertain"}
    S, GX, GY = 200, 30, 74
    s = Svg(5 * (S + GX) + GX, 80 + 2 * (S + GY) + 50,
            "Figure 3.34: Examples of the test images after conversion to 128 x 128, 4-bit grayscale",
            "Two images per class from the 40-image clean-background test set (GTSRB / VNTS), shown at 16 grey levels.")
    for i, (n, p) in enumerate(zip(names, paths)):
        img = g1.load_hex(p)
        c, r = i // 2, i % 2
        x, y = GX + c * (S + GX), 80 + r * (S + GY)
        s.add('<image x="%d" y="%d" width="%d" height="%d" style="image-rendering:pixelated" '
              'preserveAspectRatio="none" href="%s"/>' % (x, y, S, S, png_gray(img)))
        s.rect(x, y, S, S, "none", "#333", 1, 0)
        s.text(x + S / 2, y + S + 18, n + ".hex", 12.5, "middle", "#111", True, "bold")
        if n in exp:
            lab, gc = exp[n]
            s.text(x + S / 2, y + S + 36, "label %s, result %s" % (cname[lab].split()[0], cname[gc].split()[0]),
                   11, "middle", "#333" if lab == gc else BUS, True)
    s.note(GX, 80 + 2 * (S + GY) + 20, [
        "Result = shape_class of the RTL (identical to the golden model for all 40 images). The original colour images "
        "are converted to grayscale, resized to 128 x 128 and quantised to 4 bits by the author's rgb2gray_hex.py."],
        11)
    s.save("fig3_34_test_images")


FIGS = [fig_system_overview, fig_fsm_block, fig_fsm_states, fig_fsm_timing, fig_image_bram, fig_line_buffer, fig_window,
        fig_stage1_pipeline, fig_gauss, fig_grad, fig_ipu, fig_meu, fig_width_profiles,
        fig_hsd, fig_decision_tree, fig_hsd_states,
        fig_design_flow, fig_rtl_hierarchy, fig_sym_fsm, fig_sym_bram, fig_sym_lbuf, fig_sym_lbwg, fig_sym_gauss,
        fig_sym_grad, fig_sym_edges, fig_sym_s1, fig_sym_ipu, fig_sym_meu, fig_sym_hsd, fig_sym_s2, fig_sym_top,
        fig_golden_use]

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for fn in FIGS:
        fn()
    ds = sys.argv[sys.argv.index("--dataset") + 1] if "--dataset" in sys.argv else os.path.join(ROOT, "dataset")
    fig_projection_example(ds)
    fig_test_images(ds)
