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
| Integral projection unit | Row and column edge-density histograms `P_H[y]`, `P_V[x]`; top/bottom symmetry |
| Multiplierless extent | `Xmin/Xmax/Ymin/Ymax`, `N_pixels`, shift-add fill-ratio tests |
| Parallel shape recognition | Integral projection unit and multiplierless extent unit run in parallel on the same `edge_pixel` stream in one pass (no edge frame stored); their features meet in the decision tree at `frame_end` |
| Hardware shape decision | Combinational decision tree producing `shape_class[2:0]` at `frame_end` |
| Status management | Master FSM states IDLE, PREFILL, COMPUTE, FLUSH, DONE (`FSM.v`) |
| Bo dem toa do (x, y) | Coordinate counters in the master FSM, carried with each pixel |

---

## Target architecture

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
                |  | top/bottom symmetry         |   | shift-add 0.5*W*H, 0.75*W*H    |           |
                |  +--------------+--------------+   +----------------+---------------+           |
                |                 +------------- on frame_end ---------+                           |
                |                    Hardware Shape Decision Tree (comparators)                    |
                +--------------------------------------+-------------------------------------------+
                                                       v
   shape_class[2:0]: 000 none | 001 tri | 010 circle | 011 square | 100 diamond | 101 octagon | 111 uncertain
```

## Code status

Stage 1 is complete: master FSM, image BRAM, line buffers, windows, Gaussian cross, gradient cross and threshold, verified end to end against the golden model (`stage1_top`). Stage 2 is still to do.

| Status | Files | Notes |
|--------|-------|-------|
| **Active, matches target** | `Line Buffer.v`, `Window_Gen.v`, `LBuffer_WinGen.v` and their testbenches `TestLineBuffer.v`, `Test_LBuffWinGen.v`, `Test.hex` | Line buffer pool and 3x3 window generator. Column skew fixed and verified by self-checking testbenches against `Test.hex` (2026-12-01). |
| **Active, matches target** | `FSM.v` (`accelerator_fsm`), `image_bram.v`, `stage1_top.v` and testbenches `TestFSM.v`, `TestStage1Top.v` | Master FSM (runs after reset, coordinate counters, BRAM read address, `frame_end`, stops in DONE), image BRAM (`$readmemh`, 1-clock synchronous read) and the Stage 1 top level. Both testbenches pass in Icarus (2026-12-01). |
| **Active, matches target** | `Convolution_Engine.v`, `gradient_cross_engine.v`, `stage1_edge_pipeline.v` and testbenches `TestConvolutionEngine.v`, `TestGradientEngine.v`, `TestEdgePipeline.v` | Approximate multiplierless convolution engine (Gaussian cross with rounding), gradient cross engine with configurable threshold, and the Stage 1 edge pipeline with coordinate counters. 0 multipliers. All three testbenches pass against golden vectors in Icarus (2026-12-01). |
| **Archived (deprecated)** | `archive/MMIO.v`, `archive/tb_MMIO.v` | Register bridge for the retired CPU. Reference only. |
| **Archived (deprecated)** | `Top_Module.v`, `RISCV.v`, `Program_Counter.v`, `PcPlus4.v`, `Adder.v`, `PC_Source.v`, `Instruction_Memory.v`, `Control_Unit.v`, `ALU_Control.v`, `ALU_Unit.v`, `Immediate_Generator.v`, `Register_File.v`, `Data_Memory.v`, `Mux1.v`, `Mux2.v`, `Mux3.v` | RISC-V core (all in `archive/`). Do not extend or fix. |
| **Active, in progress** | `golden_model/stage1_golden.py`, `golden_model/test_stage1_golden.py`, `golden_model/gen_vectors.py`, `golden_model/vectors/` | Python golden model for Stage 1 (Gaussian cross -> gradient cross -> threshold), bit-accurate to the intended RTL, unit-tested. Stage 2 part not started. |
| **Not started** | Stage 2 modules, system top | See [Roadmap](#roadmap) |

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

Resource estimate from **Yosys** `synth_xilinx` (not Vivado, 2026-12-01): 0 DSP, 16 `RAM128X1S` (LUTRAM for the four line buffers), about 110 LUTs, 267 flip-flops. The Vivado report is roadmap item 10.

## Stage 2: shape analysis and classification

Not implemented yet. The design below comes from the project notes. **Parallel shape recognition:** the integral projection unit and the multiplierless extent unit run in parallel on the same `edge_pixel` stream, so no edge frame is stored in external RAM. Confirmed scope: one sign (one object) per frame; "parallel" does not mean multiple signs or regions.

### Integral Projection Unit

Accumulates edge-pixel density per row `P_H[y]` and per column `P_V[x]` during the scan. At `frame_end`, compares the edge density of the top region with the bottom region to measure symmetry and taper (triangle vs circle).

### Multiplier-less Extent Unit

Tracks `X_min`, `X_max`, `Y_min`, `Y_max` and the object pixel count `N_pixels`. At `frame_end` it computes `W_box` and `H_box`, then uses shift-and-add to test the fill ratio against `0.5 x W x H` and `0.75 x W x H` with no multiplier or divider.

### Hardware shape decision tree

Combinational comparators combine the extent ratio with the projection symmetry and output `shape_class[2:0]` within 1 to 2 clocks of `frame_end`:

| Code | Class |
|------|-------|
| `000` | None |
| `001` | Triangle |
| `010` | Circle |
| `011` | Square / rectangle |
| `100` | Diamond |
| `101` | Octagon |
| `110` | Reserved (unused) |
| `111` | Uncertain (features match no class reliably; exact condition to be decided with the decision tree) |

Exact thresholds are to be decided by software experiments on sample images.

## Repository layout

Active sources are in the repository root; retired code is in `archive/`. Comments in the source are in Vietnamese.

```
Stage 1 (active)      stage1_top.v  FSM.v  image_bram.v  "Line Buffer.v"  Window_Gen.v  LBuffer_WinGen.v  Convolution_Engine.v
                      gradient_cross_engine.v  stage1_edge_pipeline.v
Testbenches (active)  TestFSM.v  TestStage1Top.v  TestLineBuffer.v  Test_LBuffWinGen.v  TestConvolutionEngine.v
                      TestGradientEngine.v  TestEdgePipeline.v
Golden model          golden_model/stage1_golden.py  golden_model/test_stage1_golden.py
                      golden_model/gen_vectors.py  golden_model/vectors/ (generated golden vectors)
Project docs           README.md  CLAUDE.md (AI agent guidance)
Test data             Test.hex      128x128 4-bit image, one hex pixel per line (16,384 lines)
archive/ (deprecated)  MMIO.v  tb_MMIO.v  Top_Module.v  RISCV.v  Program_Counter.v  PcPlus4.v  Adder.v
                      PC_Source.v  Instruction_Memory.v  Control_Unit.v  ALU_Control.v  ALU_Unit.v
                      Immediate_Generator.v  Register_File.v  Data_Memory.v  Mux1.v  Mux2.v  Mux3.v
```

## Simulation

Developed in Xilinx Vivado. Any Verilog-2005 simulator works (XSim, ModelSim/Questa, Icarus Verilog). All testbenches use a 20 ns clock (50 MHz).

| Testbench | Unit | What it does |
|-----------|------|--------------|
| `TestFSM` | `accelerator_fsm` | Self-checking: starts after reset, `rd_addr` 0..16,383 without gaps and matching (x, y), `pix_valid` = `rd_en` delayed 1 clock, PREFILL = 256 clocks, one `frame_end` pulse after `edge_last`, stays in DONE |
| `TestStage1Top` | `stage1_top` | Self-checking end to end from the image BRAM: edge stream (x, y, `grad_mag`, `edge_pixel`, 15,376 pixels) vs golden, one `frame_end` exactly one clock after the last edge, no restart |
| `TestLineBuffer` | `line_buffer_pool` | Self-checking: streams `Test.hex` with one `in_valid` gap, checks `lb0`/`lb1`/`lb2` = same column of rows i-2, i-1, i (16,128 pixels) |
| `Test_LBuffWinGen` | `LBuffer_WinGen` | Self-checking: streams `Test.hex` with one `in_valid` gap, checks all 9 pixels of every interior 3x3 window (15,876 windows) |
| `TestConvolutionEngine` | `Convolution_Engine` | Self-checking: 2,005 golden vectors (corners + random), checks `out_pixel`, `valid`, `x`, `y` |
| `TestGradientEngine` | `gradient_cross_engine` | Self-checking: 505 golden vectors at 8 thresholds (4,040 checks of `grad_mag` and `edge_pixel`) |
| `TestEdgePipeline` | `stage1_edge_pipeline` | Self-checking: streams `Test.hex` with `in_valid` gaps, checks the internal Gaussian stream (15,876 pixels) and the edge stream (15,376 pixels: x, y, `grad_mag`, `edge_pixel` at T = 4) |

```sh
# run from the repository root
iverilog -g2012 -o tb_fsm TestFSM.v FSM.v && vvp tb_fsm
iverilog -g2012 -o tb_lb  TestLineBuffer.v "Line Buffer.v" && vvp tb_lb
iverilog -g2012 -o tb_lbw Test_LBuffWinGen.v LBuffer_WinGen.v "Line Buffer.v" Window_Gen.v && vvp tb_lbw
iverilog -g2012 -o tb_ce  TestConvolutionEngine.v Convolution_Engine.v && vvp tb_ce
iverilog -g2012 -o tb_ge  TestGradientEngine.v gradient_cross_engine.v && vvp tb_ge
iverilog -g2012 -o tb_s1  TestEdgePipeline.v stage1_edge_pipeline.v Convolution_Engine.v gradient_cross_engine.v LBuffer_WinGen.v "Line Buffer.v" Window_Gen.v && vvp tb_s1
iverilog -g2012 -o tb_top TestStage1Top.v stage1_top.v FSM.v image_bram.v stage1_edge_pipeline.v Convolution_Engine.v gradient_cross_engine.v LBuffer_WinGen.v "Line Buffer.v" Window_Gen.v && vvp tb_top
```

`TestLineBuffer.v`, `Test_LBuffWinGen.v` and `TestEdgePipeline.v` load `Test.hex`, and the engine testbenches load `golden_model/vectors/*.txt`, by relative path, so run the simulator from the repository root. In Vivado XSim, add `Test.hex` to the simulation sources or set the working directory accordingly.

Python golden model (Stage 1), run from the repository root (`python` on Windows):

```sh
python -m unittest discover golden_model                              # unit tests
python golden_model/stage1_golden.py Test.hex --sweep                 # edge count per threshold
python golden_model/stage1_golden.py Test.hex -t 4 --quantify --preview
python golden_model/stage1_golden.py Test.hex -t 4 --out expected_edges.txt   # 'x y edge' stream for testbenches
python golden_model/gen_vectors.py                                     # regenerate golden_model/vectors/ (T = 4 for the test stream only)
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
| 5 | Software golden model (Python) for edges, projections, extent, thresholds | In progress: Stage 1 done (`golden_model/`), Stage 2 to do |
| 6 | Integral Projection Unit | To do |
| 7 | Multiplier-less Extent Unit | To do |
| 8 | Shape decision tree and system top level with `shape_class[2:0]` | To do |
| 9 | Self-checking testbenches against the golden model | To do |
| 10 | Synthesis report: LUT, FF, BRAM, DSP = 0, power; compare with a CPU approach | To do |
| 11 | Archive deprecated RISC-V and MMIO files into `archive/` | Done |

Decided (2026-12-01):

* Target: Vivado, Kintex-7 `xc7k70tfbv676-1`, clock 100 MHz.
* Start trigger: run automatically after reset (no `start_pulse`), process one frame, then stay in DONE.
* Edge path: Gaussian cross smoothing, then gradient cross `|p12 - p10| + |p21 - p01|`, then a configurable threshold comparator; `edge_pixel` is 1-bit.
* Border handling: crop, no padding. The two cascaded 3x3 stages give a 124 x 124 valid edge region (x, y = 2..125).
* `shape_class` is widened to 3 bits: `000` none, `001` triangle, `010` circle, `011` square/rectangle, `100` diamond, `101` octagon, `110` reserved, `111` uncertain.
* Test images: a Python script generates a labeled set (15 to 30 images: triangle, circle, square/rectangle, diamond, octagon) as `.hex` files plus `labels.txt`; a looping testbench reports classification accuracy. `Test.hex` is only for early waveform debugging.
* Gaussian cross uses rounding: `g = (s + 4) >> 3`, where `s = (p11 << 2) + p01 + p10 + p12 + p21` (one extra constant add).
* All thresholds come from experiments on the Python golden model, not from theory.

Open decisions: edge threshold value; exact condition for `111` uncertain (with the decision tree design).

## Known issues

* **Not yet run in Vivado.** All results so far are from Icarus Verilog, and resource numbers from Yosys `synth_xilinx`. Yosys estimate for `stage1_top`: 0 DSP, 2 `RAMB36E1` (image), 16 `RAM128X1S` (line buffers), about 135 LUTs, 300 flip-flops.
* `edge_threshold` is a top-level input port; its value is still an open decision.

## References

Source: the project architecture notes (diagram and literature mapping, kept outside this repository). Papers cited there:

* Kryjak, Komorkiewicz, Gorgon (2018), real-time hardware-software ITS smart camera on Zynq SoC, J. Real-Time Image Processing. Basis for 1D projections.
* Khan et al. (2019), hardware architecture for object localization and shape analysis using 1D projections, Microprocessors and Microsystems.
* Guo and Wu (2023), FPGA real-time edge detection based on improved Canny, Applied Sciences. Basis for shift-and-add approximation.
* Kyriakos et al. (2022), resource and power efficient FPGA accelerators for real-time image processing, J. Imaging. Basis for the CPU-less pure-hardware approach and the resource/power comparison.
* Eide et al. (2025), FPGA implementation of AI-based road sign detection, ASIANComNet. Basis for extent features and the hardwired decision tree.

(Citations are copied from the project notes and have not been independently verified.)

## Deprecated RISC-V code

The retired core was a single-cycle RV32I subset (`Top_Module.v` = `Risc_V`) with MMIO at `0x8000_0000` (address bit 31 selected `MMIO_RegFile` over `Data_memory`). `RISCV.v` is an older single-file variant with duplicate module names. Known defects were never fixed because the core is retired (instruction ROM indexing, data memory byte addressing, no `jal`/`jalr` link write, `auipc` adding to `rs1`, only `beq`). Do not spend effort on them.
