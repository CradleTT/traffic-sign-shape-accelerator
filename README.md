# Design and Implementation of a Accelerator Traffic Sign Shape Recognition System

A **standalone, pure-hardware** Verilog accelerator that detects the outline of a traffic sign in a 128 x 128, 4-bit grayscale image and classifies its shape (triangle, circle, square/rectangle, diamond, octagon) using **parallel shape recognition**: the integral projection unit and the multiplierless extent unit run in parallel on the same edge stream in one pass. There is **no CPU** in the loop: a master FSM streams the image once, in raster order, through an edge-detection stage and a shape-analysis stage, and a combinational decision tree outputs `shape_class[2:0]` as soon as the frame ends.

Design goals: 1 pixel per clock, **0 DSP slices** (approximate, multiplierless, shift-and-add only), small BRAM/LUT/FF footprint, and a resource and power comparison against a CPU-based approach.

> **Direction change.** An earlier version used a RISC-V (RV32I) core and an MMIO bridge to drive a 3x3 convolution accelerator. That is **no longer the project approach**. Those files were moved to `archive/` and are **deprecated** (see [Code status](#code-status)).

---

## Table of contents

1. [Keywords](#keywords)
2. [Target architecture](#target-architecture)
3. [Code status](#code-status)
4. [Stage 1: pre-processing and edge detection](#stage-1-pre-processing-and-edge-detection)
5. [Stage 2: shape analysis and classification](#stage-2-shape-analysis-and-classification)
6. [Repository layout](#repository-layout)
7. [Simulation](#simulation)
8. [Roadmap](#roadmap)
9. [Known issues](#known-issues)
10. [References](#references)
11. [Deprecated RISC-V code](#deprecated-risc-v-code)

---

## Keywords

| Keyword | Meaning in this project |
|---------|-------------------------|
| Approximate calculating | Accuracy traded for area: 4-bit pixels, 5-tap cross mask, power-of-two coefficients, `>>>3` scaling, saturation to [0, 15], shift-add threshold tests |
| Hardware accelerator | Standalone CPU-less pipeline, 1 pixel per clock, 0 DSP |
| Approximate multiplierless convolution engine | Stage 1: shift-add Gaussian cross with rounding `(s + 4) >> 3` (`Convolution_Engine.v`), then gradient cross `\|p12 - p10\| + \|p21 - p01\|` and a threshold (`gradient_cross_engine.v`) |
| Shift register | 3x3 sliding-window register grid (`Window_Gen.v`) |
| Integral projection unit | Row and column edge-density histograms `P_H[y]`, `P_V[x]`; used to trim background rows/columns (`P >= max(P) >> 3`) |
| Multiplierless extent | `Xmin/Xmax/Ymin/Ymax`, `N_pixels`, per-row extent `RL[y]/RR[y]`; row widths compared with shift-add fractions of `W` |
| Parallel shape recognition | Integral projection unit and multiplierless extent unit run in parallel on the same `edge_pixel` stream in one pass (no edge frame stored); their features meet in the decision tree at `frame_end` |
| Hardware shape decision | Small FSM + comparator decision tree producing `shape_class[2:0]` about 40 clocks after `frame_end` |
| Status management | Master FSM states IDLE, PREFILL, COMPUTE, FLUSH, DONE (`FSM.v`) |
| Bo dem toa do (x, y) | Coordinate counters in the master FSM, carried with each pixel |

---

## Target architecture

Detailed RTL block diagram (every sub-block labelled `instance : module #(parameters)` as in the RTL, main signals, bit widths, module hierarchy and simulated latency; note that `LBuffer_WinGen` is one module instantiated twice, `win_gauss` with `IMG_WIDTH = 128` and `win_grad` with `IMG_WIDTH = 126`): [`docs/block_diagram.png`](docs/block_diagram.png) (vector: [`docs/block_diagram.svg`](docs/block_diagram.svg), regenerate with `python docs/gen_block_diagram.py`).

![Block diagram](docs/block_diagram.png)

Figures for the report: overall block diagram (Figure 3.1, `fig3_01_system_block_diagram`, simplified; the detailed `docs/block_diagram.svg` stays as a reference), section 3.1 (Figure 3.2 to 3.17: master FSM block, state diagram and simulated timing, image memory, line buffer pool, window generator, Stage 1 pipeline, Gaussian and gradient datapaths, integral projection unit, projection example, multiplierless extent unit, width profiles, hardware shape decision block, decision tree and state diagram) and for Chapter 3 (Figure 3.18 to 3.34: design and verification flow, RTL hierarchy drawn from the source, port-level symbols of all 13 modules from `accelerator_fsm` to `traffic_sign_top`, use of the golden model, test image examples) are in [`docs/figures/`](docs/figures/) as SVG and PNG; regenerate with `python docs/gen_figures.py --dataset dataset` (Figures 3.12 and 3.34 need the local dataset; Figure 3.4 reads `docs/figures/data/fsm_trace.csv`, produced by `docs/figures/data/tb_fsm_timing.v`). File names keep the original numbers: in the report, Figures 3.16 to 3.34 became 3.18 to 3.36 and Figures 4.34 to 4.40 moved to 4.36, 4.38, 4.39, 4.42 and 4.45 to 4.47 when the two Stage 2 examples (`docs/figures/report/stage2_example_*`, from `python docs/gen_stage2_examples.py`) and the charts (`docs/figures/report/ch4/chart_*.png`, exported from the report's Google Sheet) were added.

```
                +---------------------------- standalone accelerator ----------------------------+
 Master FSM &   |  STAGE 1: pre-process + edges                                                   |
 timing ctrl    |  Image BRAM -> Line Buffer Pool -> 3x3 Window Gen -> Approx. Multiplierless Conv|
 IDLE->PREFILL  |  ($readmemh)   (2 x 128 x 4-bit)   (shift regs)      (5-pixel cross mask)       |
 ->COMPUTE->DONE|                                                          | edge_pixel, valid,   |
 x/y counters   |                                                          | x, y                 |
 frame_end      |  STAGE 2: shape analysis (parallel, same pass)           v                      |
                |  +-----------------------------+   +--------------------------------+           |
                |  | Integral Projection Unit    |   | Multiplier-less Extent Unit    |           |
                |  | H_Proj[y], V_Proj[x]        |   | Xmin Xmax Ymin Ymax, N_pixels  |           |
                |  | trim: P >= max(P) >> 3      |   | row extent RL[y], RR[y]        |           |
                |  +--------------+--------------+   +----------------+---------------+           |
                |                 +------------- on frame_end ---------+                           |
                |          Hardware Shape Decision (row widths vs shift-add q/16 * W)              |
                +--------------------------------------+-------------------------------------------+
                                                       v
   shape_class[2:0]: 000 none | 001 tri | 010 circle | 011 square | 100 diamond | 101 octagon | 111 uncertain
```

## Code status

Stage 1 and Stage 2 RTL are complete. `traffic_sign_top` runs the whole frame after reset and outputs `shape_class[2:0]`; it matches the Python golden model bit-exactly on the 40-image clean-background test set, 34 / 40 = 85 % correct (XSim and Icarus, 2026-12-24). Vivado implementation meets 100 MHz (WNS +0.842 ns, 0 DSP, 2026-12-24). Remaining: activity-based power and the CPU comparison (roadmap item 10).

| Status | Files | Notes |
|--------|-------|-------|
| **Active, matches target** | `Line Buffer.v`, `Window_Gen.v`, `LBuffer_WinGen.v` and their testbenches `TestLineBuffer.v`, `Test_LBuffWinGen.v`, `Test.hex` | Line buffer pool and 3x3 window generator. Column skew fixed and verified by self-checking testbenches against `Test.hex` (2026-12-01). |
| **Active, matches target** | `FSM.v` (`accelerator_fsm`), `image_bram.v`, `stage1_top.v` and testbenches `TestFSM.v`, `TestStage1Top.v` | Master FSM (runs after reset, coordinate counters, BRAM read address, `frame_end`, stops in DONE), image BRAM (`$readmemh`, 1-clock synchronous read) and the Stage 1 top level. Both testbenches pass in Icarus (2026-12-01). |
| **Active, matches target** | `Convolution_Engine.v`, `gradient_cross_engine.v`, `stage1_edge_pipeline.v` and testbenches `TestConvolutionEngine.v`, `TestGradientEngine.v`, `TestEdgePipeline.v` | Approximate multiplierless convolution engine (Gaussian cross with rounding), gradient cross engine with configurable threshold, and the Stage 1 edge pipeline with coordinate counters. 0 multipliers. All three testbenches pass against golden vectors in Icarus (2026-12-01). |
| **Archived (deprecated)** | `archive/MMIO.v`, `archive/tb_MMIO.v` | Register bridge for the retired CPU. Reference only. |
| **Archived (deprecated)** | `Top_Module.v`, `RISCV.v`, `Program_Counter.v`, `PcPlus4.v`, `Adder.v`, `PC_Source.v`, `Instruction_Memory.v`, `Control_Unit.v`, `ALU_Control.v`, `ALU_Unit.v`, `Immediate_Generator.v`, `Register_File.v`, `Data_Memory.v`, `Mux1.v`, `Mux2.v`, `Mux3.v` | RISC-V core (all in `archive/`). Do not extend or fix. |
| **Active, matches target** | `integral_projection_unit.v`, `multiplierless_extent_unit.v`, `hardware_shape_decision.v`, `stage2_top.v`, `traffic_sign_top.v` and testbenches `TestIntegralProjection.v`, `TestExtentUnit.v`, `TestShapeDecision.v`, `TestTrafficSignTop.v` | Stage 2 (parallel shape recognition) and the system top level. Each block has a self-checking unit testbench against golden vectors (14 cases, all 7 class codes, PASS in Icarus, 2026-12-03). Self-checking system testbench over the labeled image set: shape class and all decision features bit-exact with the golden model, 34 / 40 correct on the clean-background test set (Icarus, 2026-12-03). |
| **Active, matches target** | `golden_model/stage1_golden.py`, `golden_model/stage2_golden.py`, `golden_model/stage2_explore.py`, `golden_model/gen_dataset_expected.py`, `golden_model/gen_stage2_vectors.py`, `golden_model/tune_decision.py`, `golden_model/select_clean.py`, `golden_model/test_stage*_golden.py`, `golden_model/gen_vectors.py`, `golden_model/vectors/` | Python golden model for Stage 1 and Stage 2 (one-pass features + hardware shape decision), bit-accurate to the RTL, unit-tested. `gen_dataset_expected.py` writes the expected results for the system testbench; `tune_decision.py` grid-searches the decision thresholds with cross-validation; `select_clean.py` applies the clean-background criterion. |

## Stage 1: pre-processing and edge detection

All pixels are 4-bit unsigned (0 to 15). Image size is set by `IMG_WIDTH` and `IMG_HEIGHT` (default 128 x 128 = 16,384 pixels).

### Master FSM (`FSM.v`): status management

| State | Behaviour |
|-------|-----------|
| `S_IDLE` | One clock after reset is released, then starts automatically (no `start_pulse`) |
| `S_PREFILL` | Reads the first `2 x IMG_WIDTH` pixels (fills both line buffers) |
| `S_COMPUTE` | Reads the remaining pixels, 1 per clock |
| `S_FLUSH` | Reading is finished; waits for `edge_last` (edge pixel at (W-3, H-3) leaves the pipeline) |
| `S_DONE` | `acc_done = 1`, stays here until the next reset (one frame per reset) |

Coordinate counters `x_cnt`, `y_cnt` and the read address `rd_addr` increment while `rd_en` is high (the address is a separate counter, so no `y * W` multiplier). The image BRAM reads synchronously, so `pix_valid` is `rd_en` delayed one clock and matches the BRAM data. `frame_end` is a one-clock pulse one clock after the last edge pixel.

### Image BRAM (`image_bram.v`) and Stage 1 top (`stage1_top.v`)

`image_bram` holds the 4-bit image (`$readmemh(INIT_FILE)`, default `Test.hex`) with a 1-clock synchronous read, so Vivado infers block RAM. `stage1_top` connects `accelerator_fsm` -> `image_bram` -> `stage1_edge_pipeline` and generates `edge_last`. With `Test.hex`, `frame_end` arrives 16,397 clocks after reset (16,384 pixels plus 13 clocks of pipeline latency), about 164 us at 100 MHz.

### Line buffer pool (`Line Buffer.v`)

Two chained `line_buffer_ram` instances of depth `IMG_WIDTH` (read-before-write, written so Vivado infers BRAM or SRL), with a shared circular pointer. Outputs three vertically aligned pixels (same column) per clock: `lb0_pixel` (row i-2), `lb1_pixel` (row i-1), `lb2_pixel` (row i). A two-stage alignment pipeline makes this work: stage A reads/writes `lb1` at `ptr` and registers row i; stage B reads/writes `lb0` at the delayed column `ptr_a` with the data just read from `lb1`, and registers rows i and i-1 once more. **Latency is 2 clocks**; `out_valid` is `in_valid` delayed 2 cycles and gaps in `in_valid` are allowed.

### 3x3 window generator (`Window_Gen.v`, wrapped with the line buffer by `LBuffer_WinGen.v`)

A 3 x 3 grid of shift registers, shifting on `win_en` (1 clock). `LBuffer_WinGen` exposes `win_valid` (`in_valid` delayed 3 clocks). For the pixel at (y, x) the window is centred on (y-1, x-1); it is a full interior window only when y >= 2 and x >= 2 (126 x 126 windows), otherwise it wraps across rows and must be masked downstream.

```
p00 p01 p02     <- row i-2
p10 p11 p12     <- row i-1
p20 p21 p22     <- row i
```

### Approximate multiplierless convolution engine (`Convolution_Engine.v`): Gaussian cross

Fixed cross (neighbour-4) kernel `[0 1 0; 1 4 1; 0 1 0] / 8`; only `p01, p10, p11, p12, p21` are used. No multipliers:

```
s = (p11 << 2) + p01 + p10 + p12 + p21      0..120
g = (s + 4) >> 3                            rounding, 0..15
```

Stage 1 (registered): `p10 + p12`, `p01 + p21`, `(p11 << 2) + 4`. Stage 2 (registered): sum and `>> 3`. **Latency 2 clocks**; `valid`, `x`, `y` travel with the data. The maximum `(120 + 4) >> 3 = 15` cannot leave [0, 15], so no saturation logic is needed.

### Gradient cross engine (`gradient_cross_engine.v`)

```
d = |p12 - p10| + |p21 - p01|               0..30 (L1 approximation)
edge_pixel = (d >= edge_threshold)          1-bit, threshold is an input port
```

Absolute values use a comparator and a subtractor. **Latency 2 clocks**. `grad_mag` is also output for debugging.

### Stage 1 edge pipeline (`stage1_edge_pipeline.v`)

```
in_pixel -> LBuffer_WinGen (W) -> Convolution_Engine -> LBuffer_WinGen (W-2) -> gradient_cross_engine -> edge_pixel
```

Each window generator is followed by coordinate counters (x, y) that count `win_valid`, so gaps in `in_valid` are tolerated. Only full interior windows are passed on (no padding): the Gaussian stream covers x, y = 1..126 (126 x 126) and the edge stream covers x, y = 2..125 (124 x 124). `edge_x`, `edge_y` are original-image coordinates. Per-stage latency: window 3 clocks, Gaussian 2, window 3, gradient 2, plus the row delay of each line buffer.

Resource estimate from **Yosys** `synth_xilinx` (not Vivado, 2026-12-01): 0 DSP, 16 `RAM128X1S` (LUTRAM for the four line buffers), about 110 LUTs, 267 flip-flops. Vivado numbers for the whole design are in [Known issues](#known-issues).

## Stage 2: shape analysis and classification

Block-level design (ports, datapath, control FSM, timing, resources): [`docs/stage2_design.md`](docs/stage2_design.md).

**Parallel shape recognition:** the integral projection unit and the multiplierless extent unit consume the same `edge_pixel` stream concurrently, in one pass, with no edge-frame storage. Only per-row and per-column arrays (128 entries each) are kept. Confirmed scope: one sign per frame. Edge threshold `T = 3` (chosen from golden-model experiments). All arithmetic is shifts, adds and comparators; 0 multipliers.

### Integral projection unit (`integral_projection_unit.v`)

* `P_H[y]` = edge count of row `y`: a row counter, written into the array at the last valid column (`x = W-3`).
* `P_V[x]` = edge count of column `x`: read-modify-write each valid pixel (cleared on the first valid row).
* Tracks `max(P_H)` and `max(P_V)`. Asynchronous read ports (LUTRAM) for the decision unit.

### Multiplierless extent unit (`multiplierless_extent_unit.v`)

* Global `Xmin/Xmax/Ymin/Ymax` and `N_pixels` (comparators and a counter; kept for debug and reporting).
* Per-row extent: `RL[y]`, `RR[y]` = leftmost / rightmost edge x in row `y`, and `HAS[y]`, written at row end.

### Hardware shape decision (`hardware_shape_decision.v`)

A small FSM starts on `frame_end` and gives `shape_class` about 40 clocks later (one array read per clock):

1. **Background trimming by integral projection:** `y0`/`y1` = first/last row with `P_H >= max(1, max(P_H) >> 3)`, `x0`/`x1` likewise from `P_V`. This removes poles and clutter that inflate the raw bounding box. `W = x1-x0+1`, `H = y1-y0+1`.
2. **Size and aspect:** no edges, or `W < 16` or `H < 16` -> `000`. `W > 2H` or `H > 2W` -> `111` uncertain.
3. **Row-width samples:** at `y0 + (H >> 4)`, `(H >> 3)`, `(H >> 2)`, `(H >> 1)` (1/16, 1/8, 1/4, 1/2 of the height) read `RL/RR`, clamp to `[x0, x1]` and take the maximum width over +-2 rows, giving `r1, r2, r4, r8`.
4. **Decision tree** (`r/W < q/16` is tested as `(r << 4) < q*W`, with `q*W` by shift-add):

| Order | Test | Result |
|-------|------|--------|
| 1 | `r8 < 13/16 W` (narrow at mid-height) | `001` triangle |
| 2 | `r1 >= 11/16 W` (wide near the top) | `011` square / rectangle |
| 3 | `r2 < 7/16 W` (narrow at 1/8 height) | `100` diamond |
| 4 | `r4 < 14/16 W` | `101` octagon |
| 5 | otherwise | `010` circle |

| Code | Class |
|------|-------|
| `000` | None (no edges or object smaller than 16 px) |
| `001` | Triangle |
| `010` | Circle |
| `011` | Square / rectangle |
| `100` | Diamond |
| `101` | Octagon |
| `110` | Reserved (unused) |
| `111` | Uncertain (aspect ratio above 2:1) |

All thresholds are module parameters (`TRIM_SHIFT`, `MIN_SIZE`, `Q_MID`, `Q_TOP`, `Q_DIA`, `Q_OCT`) and equal `DECISION_PARAMS` in `golden_model/stage2_golden.py`. They come from experiments on real images (GTSRB and VNTS) with `golden_model/tune_decision.py` (grid search over q = 1..16 plus cross-validation):

| Image set | Images | Correct | Leave-one-out |
|-----------|--------|---------|---------------|
| **Clean-background test set (official)** | 40 (10 tri, 9 cir, 9 sq, 5 dia, 7 oct) | **34 / 40 = 85.0 %** | 82.5 % |
| All 80 collected images (16 per class) | 80 | 45 / 80 = 56 % (best tuning) | 55 % |
| Original first set | 28 | 27 / 28 | 26 / 28 |

The same thresholds are optimal on all three sets. **Scope limit:** the design assumes a plain background around the sign. Textured backgrounds (trees, buildings) put edges everywhere, so the trimmed box and the row extents `RL/RR` cover the whole frame and most such images are classified as square. Raising the edge threshold, using a saturation channel instead of gray, or cropping tighter to the sign were tried and did not help (2026-12-02). The official test set keeps the images whose edge density in the 8 px border band of the valid region is at most 0.20 at `T = 3` (`golden_model/select_clean.py`, label-free). Misses on that set: `cir_03`, `dia_16` -> octagon; `cir_13` -> square; `cir_09`, `sq_08` -> triangle; `tri_13` -> uncertain (sign cut by the frame edge).

### Stage 2 top (`stage2_top.v`) and system top (`traffic_sign_top.v`)

`stage2_top` mirrors `stage1_top`: it wraps `integral_projection_unit` + `multiplierless_extent_unit` (in parallel on the edge stream) and `hardware_shape_decision` (start = `frame_end`), with the shared array read ports inside. Ports: `edge_valid`, `edge_pixel`, `edge_x`, `edge_y`, `frame_end` in; `shape_class[2:0]`, `class_valid`, `decision_done` out.

`traffic_sign_top` = `stage1_top` -> `stage2_top`. Ports: `clk`, `reset`, `edge_threshold[4:0]`, `shape_class[2:0]`, `class_valid` (1-clock pulse), `decision_done`, `acc_busy`. One frame takes about 16,436 clocks after reset (about 164 us at 100 MHz).

## Repository layout

Active sources are in the repository root; retired code is in `archive/`. Comments in the source are in Vietnamese.

```
System top            traffic_sign_top.v  (stage1_top + stage2_top)
Stage 1 (active)      stage1_top.v  FSM.v  image_bram.v  "Line Buffer.v"  Window_Gen.v  LBuffer_WinGen.v  Convolution_Engine.v
                      gradient_cross_engine.v  stage1_edge_pipeline.v
Stage 2 (active)      stage2_top.v  integral_projection_unit.v  multiplierless_extent_unit.v  hardware_shape_decision.v
Testbenches (active)  TestTrafficSignTop.v  TestIntegralProjection.v  TestExtentUnit.v  TestShapeDecision.v  TestFSM.v  TestStage1Top.v  TestLineBuffer.v  Test_LBuffWinGen.v
                      TestConvolutionEngine.v  TestGradientEngine.v  TestEdgePipeline.v
Golden model          golden_model/stage1_golden.py  golden_model/stage2_golden.py  golden_model/stage2_explore.py
                      golden_model/gen_dataset_expected.py  golden_model/test_stage1_golden.py
                      golden_model/test_stage2_golden.py  golden_model/gen_vectors.py  golden_model/vectors/
Labeled image set     dataset/ (local only, not in the repository: hex/<name>.hex, labels.txt, tb_expected.txt)
Project docs           README.md  CLAUDE.md (AI agent guidance)  docs/stage2_design.md (Stage 2 block design)  docs/block_diagram.svg/.png + gen_block_diagram.py (overall block diagram)
Test data             Test.hex      128x128 4-bit image, one hex pixel per line (16,384 lines)
archive/ (deprecated)  MMIO.v  tb_MMIO.v  Top_Module.v  RISCV.v  Program_Counter.v  PcPlus4.v  Adder.v
                      PC_Source.v  Instruction_Memory.v  Control_Unit.v  ALU_Control.v  ALU_Unit.v
                      Immediate_Generator.v  Register_File.v  Data_Memory.v  Mux1.v  Mux2.v  Mux3.v
```

## Simulation

Developed in Xilinx Vivado. Any Verilog-2005 simulator works (XSim, ModelSim/Questa, Icarus Verilog). All testbenches use a 20 ns clock (50 MHz).

| Testbench | Unit | What it does |
|-----------|------|--------------|
| `TestTrafficSignTop` | `traffic_sign_top` | Self-checking system test: loops over `dataset/tb_expected.txt`, loads each image into the BRAM, resets, waits for `class_valid`; checks `shape_class` and the decision features (`x0, x1, y0, y1, r1, r2, r4, r8`) bit-exact with the golden model and prints Classification Accuracy (%) against the labels |
| `TestIntegralProjection` | `integral_projection_unit` | Self-checking: 14 edge maps from `golden_model/vectors/s2_edges.txt` streamed with `in_valid` gaps; checks `max_ph`, `max_pv` and all 128 entries of `P_H` and `P_V` |
| `TestExtentUnit` | `multiplierless_extent_unit` | Self-checking: same 14 edge maps; checks `Xmin/Xmax/Ymin/Ymax`, `N_pixels`, and `HAS`, `RL`, `RR` of rows 2..125 |
| `TestShapeDecision` | `hardware_shape_decision` | Self-checking: the testbench holds the golden arrays and answers `rd_row`/`rd_col`; checks `shape_class`, `x0, x1, y0, y1, r1, r2, r4, r8`, a single `class_valid` pulse and `decision_done`; the 14 cases cover all 7 codes |
| `TestFSM` | `accelerator_fsm` | Self-checking: starts after reset, `rd_addr` 0..16,383 without gaps and matching (x, y), `pix_valid` = `rd_en` delayed 1 clock, PREFILL = 256 clocks, one `frame_end` pulse after `edge_last`, stays in DONE |
| `TestStage1Top` | `stage1_top` | Self-checking end to end from the image BRAM: edge stream (x, y, `grad_mag`, `edge_pixel`, 15,376 pixels) vs golden, one `frame_end` exactly one clock after the last edge, no restart |
| `TestLineBuffer` | `line_buffer_pool` | Self-checking: streams `Test.hex` with one `in_valid` gap, checks `lb0`/`lb1`/`lb2` = same column of rows i-2, i-1, i (16,128 pixels) |
| `Test_LBuffWinGen` | `LBuffer_WinGen` | Self-checking: streams `Test.hex` with one `in_valid` gap, checks all 9 pixels of every interior 3x3 window (15,876 windows) |
| `TestConvolutionEngine` | `Convolution_Engine` | Self-checking: 2,005 golden vectors (corners + random), checks `out_pixel`, `valid`, `x`, `y` |
| `TestGradientEngine` | `gradient_cross_engine` | Self-checking: 505 golden vectors at 8 thresholds (4,040 checks of `grad_mag` and `edge_pixel`) |
| `TestEdgePipeline` | `stage1_edge_pipeline` | Self-checking: streams `Test.hex` with `in_valid` gaps, checks the internal Gaussian stream (15,876 pixels) and the edge stream (15,376 pixels: x, y, `grad_mag`, `edge_pixel` at T = 4) |

```sh
# run from the repository root
python golden_model/gen_dataset_expected.py      # needs the local dataset/ folder; writes dataset/tb_expected.txt
iverilog -g2012 -o tb_sys TestTrafficSignTop.v traffic_sign_top.v stage1_top.v FSM.v image_bram.v stage1_edge_pipeline.v Convolution_Engine.v gradient_cross_engine.v LBuffer_WinGen.v "Line Buffer.v" Window_Gen.v stage2_top.v integral_projection_unit.v multiplierless_extent_unit.v hardware_shape_decision.v && vvp tb_sys
iverilog -g2012 -o tb_ipu TestIntegralProjection.v integral_projection_unit.v && vvp tb_ipu
iverilog -g2012 -o tb_meu TestExtentUnit.v multiplierless_extent_unit.v && vvp tb_meu
iverilog -g2012 -o tb_hsd TestShapeDecision.v hardware_shape_decision.v && vvp tb_hsd
iverilog -g2012 -o tb_fsm TestFSM.v FSM.v && vvp tb_fsm
iverilog -g2012 -o tb_lb  TestLineBuffer.v "Line Buffer.v" && vvp tb_lb
iverilog -g2012 -o tb_lbw Test_LBuffWinGen.v LBuffer_WinGen.v "Line Buffer.v" Window_Gen.v && vvp tb_lbw
iverilog -g2012 -o tb_ce  TestConvolutionEngine.v Convolution_Engine.v && vvp tb_ce
iverilog -g2012 -o tb_ge  TestGradientEngine.v gradient_cross_engine.v && vvp tb_ge
iverilog -g2012 -o tb_s1  TestEdgePipeline.v stage1_edge_pipeline.v Convolution_Engine.v gradient_cross_engine.v LBuffer_WinGen.v "Line Buffer.v" Window_Gen.v && vvp tb_s1
iverilog -g2012 -o tb_top TestStage1Top.v stage1_top.v FSM.v image_bram.v stage1_edge_pipeline.v Convolution_Engine.v gradient_cross_engine.v LBuffer_WinGen.v "Line Buffer.v" Window_Gen.v && vvp tb_top
```

Testbenches open `Test.hex`, `golden_model/vectors/*.txt` and `dataset/` through a small `tb_path()` function that finds the repository root (marker `golden_model/stage2_golden.py`) from the run directory: the root itself (Icarus), `sim/xsim_run/` (batch XSim) or `<project>.sim/sim_1/behav/xsim/` of a Vivado project created in the root or in `vivado/<name>/`. No file copying or absolute paths are needed.

**Vivado XSim** (full steps in [`docs/vivado_simulation.md`](docs/vivado_simulation.md)):

* Batch, all 11 testbenches with a PASS/FAIL summary: in the Vivado Tcl Console, `source {D:/CAPSTONE PROJECT/CODE/sim/run_xsim.tcl}` (or `vivado -mode batch -source sim/run_xsim.tcl` from the root). Logs go to `sim/xsim_run/`.
* GUI project: `source .../sim/create_vivado_project.tcl` creates `vivado/tsa/tsa.xpr` (part `xc7k70tfbv676-1`, sim top `TestTrafficSignTop`, run time `-all`); then Run Behavioral Simulation.
* Implementation: add `timing.xdc` (`create_clock` 10 ns on `clk`) to the project as a constraint file; the script does not add it.
* One image only: `+IMG=<name>` (for example `-testplusarg IMG=cir_03` in `xsim.simulate.xsim.more_options`) or `IMG_DEFAULT` in `TestTrafficSignTop.v`; empty runs all images.
* Run `python golden_model/gen_dataset_expected.py` first so `dataset/tb_expected.txt` matches the local images.

Python golden model, run from the repository root (`python` on Windows):

```sh
python -m unittest discover golden_model                              # unit tests
python golden_model/stage1_golden.py Test.hex --sweep                 # edge count per threshold
python golden_model/stage1_golden.py Test.hex -t 4 --quantify --preview
python golden_model/stage1_golden.py Test.hex -t 4 --out expected_edges.txt   # 'x y edge' stream for testbenches
python golden_model/gen_vectors.py                                     # regenerate golden_model/vectors/ (T = 4 for the test stream only)
python golden_model/gen_stage2_vectors.py                              # regenerate golden_model/vectors/s2_*.txt (Stage 2 unit tests)
python golden_model/stage2_golden.py dataset/hex/tri_01.hex -t 3      # Stage 2 features and shape_class for one image
```

`--grad-border none` (default) gives a 124 x 124 valid region; `zero` or `replicate` gives 126 x 126. `--cmp ge|gt` selects `d >= T` or `d > T`. `--gauss round` (default, approved) or `trunc` (comparison only).

In Vivado, add only the active design files and the testbench you need. Never add `RISCV.v` together with the individual RISC-V files (duplicate module names).

## Roadmap

| # | Item | Status |
|---|------|--------|
| 1 | Line buffer pool, 3x3 window generator | Done (column skew fixed, self-checking testbenches pass in Icarus, 2026-12-01) |
| 2 | Rework `Convolution_Engine` to multiplier-less shift-and-negate, fixed kernels, add testbench | Done: Gaussian cross + gradient cross + threshold edge pipeline, self-checking against golden vectors (2026-12-01) |
| 3 | Rework `FSM.v` into master FSM: `x`/`y` counters, `frame_end`, no MMIO | Done (self-checking `TestFSM`, 2026-12-01) |
| 4 | Image BRAM wrapper (`$readmemh`) and Stage 1 top level; fix pipeline/address alignment and borders | Done (`stage1_top`, end-to-end match with golden model, 2026-12-01) |
| 5 | Software golden model (Python) for edges, projections, extent, thresholds | Done (`golden_model/`, 2026-12-02) |
| 6 | Integral Projection Unit | Done (2026-12-02) |
| 7 | Multiplier-less Extent Unit | Done (2026-12-02) |
| 8 | Shape decision tree and system top level with `shape_class[2:0]` | Done (`hardware_shape_decision`, `stage2_top` (2026-12-03), `traffic_sign_top`, 2026-12-02) |
| 9 | Self-checking testbenches against the golden model | Done (`TestTrafficSignTop`: 34 / 40 on the clean-background test set, bit-exact with golden, 2026-12-03) |
| 10 | Synthesis report: LUT, FF, BRAM, DSP = 0, power; compare with a CPU approach | In progress: timing and resources done (100 MHz met, 2026-12-24); accurate power and CPU comparison to do |
| 11 | Archive deprecated RISC-V and MMIO files into `archive/` | Done |

Decided (2026-12-01):

* Target: Vivado, Kintex-7 `xc7k70tfbv676-1`, clock 100 MHz.
* Start trigger: run automatically after reset (no `start_pulse`), process one frame, then stay in DONE.
* Edge path: Gaussian cross smoothing, then gradient cross `|p12 - p10| + |p21 - p01|`, then a configurable threshold comparator; `edge_pixel` is 1-bit.
* Border handling: crop, no padding. The two cascaded 3x3 stages give a 124 x 124 valid edge region (x, y = 2..125).
* `shape_class` is widened to 3 bits: `000` none, `001` triangle, `010` circle, `011` square/rectangle, `100` diamond, `101` octagon, `110` reserved, `111` uncertain.
* Test images: real traffic sign images (GTSRB and VNTS, no synthetic images), converted to 128 x 128 4-bit `.hex` by the author's `rgb2gray_hex` script, with `labels.txt`. 80 images were collected (16 per class); the official test set is the 40 with a clean background (decided 2026-12-03, criterion above). The images are kept locally and not committed. A looping testbench reports classification accuracy. `Test.hex` is only for early waveform debugging.
* Gaussian cross uses rounding: `g = (s + 4) >> 3`, where `s = (p11 << 2) + p01 + p10 + p12 + p21` (one extra constant add).
* All thresholds come from experiments on the Python golden model, not from theory.

Decided (2026-12-02):

* Edge threshold `T = 3`.
* Stage 2 design: integral projection trimming (`>> 3`), row-width samples at 1/16, 1/8, 1/4, 1/2 height and the decision tree above (`Q_MID = 13`, `Q_TOP = 11`, `Q_DIA = 7`, `Q_OCT = 14`, `MIN_SIZE = 16`).
* `000` = no edges or `W`/`H` < 16 px; `111` uncertain = aspect ratio above 2:1.

## Known issues

* **Vivado implementation (2024.2, routed, 2026-12-24, `xc7k70tfbv676-1`, 10 ns clock):** timing met, WNS +0.842 ns, WHS +0.050 ns, 0 of 2,004 endpoints failing. 625 LUTs (148 as memory), 412 flip-flops, 2 `RAMB36` (image), **0 DSP**. The first run failed (WNS -1.695 ns, 45 endpoints); registering the sample row address in `hardware_shape_decision` fixed it (+1 clock per frame, bit-exact with golden in Icarus).
* **Vivado power is a rough estimate only:** 0.096 W total (0.015 W dynamic, 0.081 W static) with confidence level Low.
* **I/O is not constrained yet:** no input/output delays, pin locations or I/O standards (TIMING-18, NSTD-1, UCIO-1), so I/O timing is unchecked and these must be set before a bitstream.
* **Textured backgrounds are out of scope:** 85 % on the 40 clean-background images, about 56 % on all 80 collected images. Diamond has only 5 clean images. The smallest threshold margin is 0.14/16 of `W`.
* `TestTrafficSignTop` needs the local `dataset/` folder (not in the repository); run `gen_dataset_expected.py` first.
* `edge_threshold` is a top-level input port; the decided value is 3.

## References

Citations follow APA 7th edition, as in the capstone report. The report holds the full list; the sources below are the ones each block relies on.

**Stage 1 and approximate calculating**

* Cintra, R. J., Martinez, P., Leite, A., Coutinho, V. A., Bayer, F. M., Madanayake, A., & Coelho, D. F. G. (2024). Gaussian kernel approximations require only bit-shifts. *Information, 15*(10), Article 618. https://doi.org/10.3390/info15100618. Power-of-two Gaussian kernel.
* Singh, N., & Agrawal, S. (2016). Design and implementation of low complexity sharpening filter for image scaling applications. *International Journal of Advanced and Innovative Research, 5*(4), 427-431. Cross mask without the four corner coefficients (shown there for a sharpening filter).
* Guo, L., & Wu, S. (2023). FPGA implementation of a real-time edge detection system based on an improved Canny algorithm. *Applied Sciences, 13*(2), Article 870. https://doi.org/10.3390/app13020870. L1 gradient magnitude and two-row FIFO window.
* Shi, R., Wong, J. S. J., & So, H. K.-H. (2019). High-throughput line buffer microarchitecture for arbitrary sized streaming image processing. *Journal of Imaging, 5*(3), Article 34. https://doi.org/10.3390/jimaging5030034. Line buffers, 3x3 window, dropped border windows.
* Nausheen, N., Seal, A., Khanna, P., & Halder, S. (2018). A FPGA based implementation of Sobel edge detection. *Microprocessors and Microsystems, 56*, 84-91. https://doi.org/10.1016/j.micpro.2017.10.011. Single edge threshold, right shifts instead of a divider.
* Leon, V., Hanif, M. A., Armeniakos, G., Jiao, X., Shafique, M., Pekmestzi, K., & Soudris, D. (2025). Approximate computing survey, Part I: Terminology and software & hardware approximation techniques. *ACM Computing Surveys, 57*(7), 1-36. https://doi.org/10.1145/3716845. Background on approximate calculating.
* Garcia, R., & Volkova, A. (2023). Toward the multiple constant multiplication at minimal hardware cost. *IEEE Transactions on Circuits and Systems I: Regular Papers, 70*(5), 1976-1988. https://doi.org/10.1109/TCSI.2023.3241859. Shift-and-add constant multiplication.

**Stage 2**

* Brunelli, R., & Poggio, T. (1993). Face recognition: Features versus templates. *IEEE Transactions on Pattern Analysis and Machine Intelligence, 15*(10), 1042-1052. Integral projection.
* Maldonado-Bascón, S., Lafuente-Arroyo, S., Gil-Jiménez, P., Gómez-Moreno, H., & López-Ferreras, F. (2007). Road-sign detection and recognition based on support vector machines. *IEEE Transactions on Intelligent Transportation Systems, 8*(2), 264-278. https://doi.org/10.1109/TITS.2007.895311. Distance to borders, the closest published precedent for the row extents (classified there with SVMs, not a decision tree).
* Quinlan, J. R. (1986). Induction of decision trees. *Machine Learning, 1*(1), 81-106. Decision tree classification.
* Summers, S., Di Guglielmo, G., Duarte, J., Harris, P., Hoang, D., Jindariani, S., Kreinar, E., Loncar, V., Ngadiuba, J., Pierini, M., Rankin, D., Tran, N., & Wu, Z. (2020). Fast inference of boosted decision trees in FPGAs for particle physics. *Journal of Instrumentation, 15*(5), Article P05026. https://doi.org/10.1088/1748-0221/15/05/P05026. Decision trees as constant comparators, 0 DSP.
* Khataei, A., & Bazargan, K. (2025). TreeLUT: An efficient alternative to deep neural networks for inference acceleration using gradient boosted decision trees. In *Proceedings of the 2025 ACM/SIGDA International Symposium on Field Programmable Gate Arrays* (pp. 14-24). ACM. https://arxiv.org/abs/2501.01511. LUT-only tree inference.

**Accelerator approach**

* Dally, W. J., Turakhia, Y., & Han, S. (2020). Domain-specific hardware accelerators. *Communications of the ACM, 63*(7), 48-57. Why a dedicated datapath avoids instruction overhead.

The papers above supply the building blocks only. Combining integral projection, row extents and a decision tree in one multiplierless pass, the four sampling heights, the five-row window, the order of the tests and all thresholds are this project's own design, evaluated with the Python golden model.

## Deprecated RISC-V code

The retired core was a single-cycle RV32I subset (`Top_Module.v` = `Risc_V`) with MMIO at `0x8000_0000` (address bit 31 selected `MMIO_RegFile` over `Data_memory`). `RISCV.v` is an older single-file variant with duplicate module names. Known defects were never fixed because the core is retired (instruction ROM indexing, data memory byte addressing, no `jal`/`jalr` link write, `auipc` adding to `rs1`, only `beq`). Do not spend effort on them.
