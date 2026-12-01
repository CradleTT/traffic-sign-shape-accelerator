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
| Approximate multiplierless convolution engine | Stage 1: shift-and-negate, 2-tier adder tree, `>>>3` and saturation (`Convolution_Engine.v`) |
| Shift register | 3x3 sliding-window register grid (`Window_Gen.v`) |
| Integral projection unit | Row and column edge-density histograms `P_H[y]`, `P_V[x]`; top/bottom symmetry |
| Multiplierless extent | `Xmin/Xmax/Ymin/Ymax`, `N_pixels`, shift-add fill-ratio tests |
| Parallel shape recognition | Integral projection unit and multiplierless extent unit run in parallel on the same `edge_pixel` stream in one pass (no edge frame stored); their features meet in the decision tree at `frame_end` |
| Hardware shape decision | Combinational decision tree producing `shape_class[2:0]` at `frame_end` |
| Status management | Master FSM states IDLE, PREFILL, COMPUTE, DONE (`FSM.v`) |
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

The existing code covers only part of Stage 1. Stage 2 and the new master controller do not exist yet.

| Status | Files | Notes |
|--------|-------|-------|
| **Active, matches target** | `Line Buffer.v`, `Window_Gen.v`, `LBuffer_WinGen.v` and their testbenches `TestLineBuffer.v`, `Test_LBuffWinGen.v`, `Test.hex` | Line buffer pool and 3x3 window generator. Column skew fixed and verified by self-checking testbenches against `Test.hex` (2026-12-01). |
| **Active, needs rework** | `FSM.v` (`accelerator_fsm`) | Has IDLE/PREFILL/COMPUTE/DONE, but no `(x, y)` counters, no `frame_end` pulse, and it is driven by an MMIO `start_pulse`. Rework into the master FSM and timing controller. Test: `TestFSM.v`. |
| **Active, needs rework** | `Convolution_Engine.v` | Cross mask, 2-level adder tree and `>>>3` saturation are right. It still uses 5 hardware multipliers and takes `k0..k8` as inputs. The target replaces them with shift-and-negate (`<<1`, `<<2`) and fixed kernels. No testbench yet. |
| **Archived (deprecated)** | `archive/MMIO.v`, `archive/tb_MMIO.v` | Register bridge for the retired CPU. Reference only. |
| **Archived (deprecated)** | `Top_Module.v`, `RISCV.v`, `Program_Counter.v`, `PcPlus4.v`, `Adder.v`, `PC_Source.v`, `Instruction_Memory.v`, `Control_Unit.v`, `ALU_Control.v`, `ALU_Unit.v`, `Immediate_Generator.v`, `Register_File.v`, `Data_Memory.v`, `Mux1.v`, `Mux2.v`, `Mux3.v` | RISC-V core (all in `archive/`). Do not extend or fix. |
| **Active, in progress** | `golden_model/stage1_golden.py`, `golden_model/test_stage1_golden.py` | Python golden model for Stage 1 (Gaussian cross -> gradient cross -> threshold), bit-accurate to the intended RTL, unit-tested. Stage 2 part not started. |
| **Not started** | Stage 2 modules, system top, image BRAM wrapper | See [Roadmap](#roadmap) |

## Stage 1: pre-processing and edge detection

All pixels are 4-bit unsigned (0 to 15). Image size is set by `IMG_WIDTH` and `IMG_HEIGHT` (default 128 x 128 = 16,384 pixels).

### Master FSM (`FSM.v`, current state)

| State | Behaviour |
|-------|-----------|
| `S_IDLE` | Waits for `start_pulse`; counters reset |
| `S_PREFILL` | Reads the first `2 x IMG_WIDTH` pixels to fill both line buffers |
| `S_COMPUTE` | Streams the remaining pixels; `rd_addr` and `wr_addr` increment every clock |
| `S_DONE` | One cycle with `acc_done = 1`, then IDLE |

Target additions: `x_cnt`/`y_cnt` coordinates travelling with each output pixel, and a `frame_end` pulse after the last pixel clears the pipeline.

### Line buffer pool (`Line Buffer.v`)

Two chained `line_buffer_ram` instances of depth `IMG_WIDTH` (read-before-write, written so Vivado infers BRAM or SRL), with a shared circular pointer. Outputs three vertically aligned pixels (same column) per clock: `lb0_pixel` (row i-2), `lb1_pixel` (row i-1), `lb2_pixel` (row i). A two-stage alignment pipeline makes this work: stage A reads/writes `lb1` at `ptr` and registers row i; stage B reads/writes `lb0` at the delayed column `ptr_a` with the data just read from `lb1`, and registers rows i and i-1 once more. **Latency is 2 clocks**; `out_valid` is `in_valid` delayed 2 cycles and gaps in `in_valid` are allowed.

### 3x3 window generator (`Window_Gen.v`, wrapped with the line buffer by `LBuffer_WinGen.v`)

A 3 x 3 grid of shift registers, shifting on `win_en` (1 clock). `LBuffer_WinGen` exposes `win_valid` (`in_valid` delayed 3 clocks). For the pixel at (y, x) the window is centred on (y-1, x-1); it is a full interior window only when y >= 2 and x >= 2 (126 x 126 windows), otherwise it wraps across rows and must be masked downstream.

```
p00 p01 p02     <- row i-2
p10 p11 p12     <- row i-1
p20 p21 p22     <- row i
```

### Approximate multiplierless convolution engine (`Convolution_Engine.v`)

Cross (neighbour-4) mask: only `p01, p10, p11, p12, p21` are used.

```
 .   k1   .         p01
 k3  k4  k5    x    p10 p11 p12
 .   k7   .         p21
```

1. **Multiply** (registered). Current RTL: 5 multipliers. **Target:** shift-and-negate unit (coefficients restricted to powers of two, `<<1`, `<<2`, and negation), no multipliers.
2. **Reduced 2-tier adder tree** (registered): `left + right`, `top + bottom`, then plus centre.
3. **Scale and saturate**: arithmetic shift `>>> 3` (target: rounding `(s + 4) >> 3`, decided 2026-12-01) for the Gaussian cross kernel `[0 1 0; 1 4 1; 0 1 0]`, then clamp to [0, 15]. Edge kernels (Sobel-style) are clamped to the same range to give `edge_pixel`.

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
Stage 1 (active)      FSM.v  "Line Buffer.v"  Window_Gen.v  LBuffer_WinGen.v  Convolution_Engine.v
Testbenches (active)  TestFSM.v  TestLineBuffer.v  Test_LBuffWinGen.v
Golden model          golden_model/stage1_golden.py  golden_model/test_stage1_golden.py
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
| `TestFSM` | `accelerator_fsm` | Self-checking: PREFILL = 256 cycles, COMPUTE = 16,128, one `acc_done` pulse, final `rd_addr` (current FSM, before rework) |
| `TestLineBuffer` | `line_buffer_pool` | Self-checking: streams `Test.hex` with one `in_valid` gap, checks `lb0`/`lb1`/`lb2` = same column of rows i-2, i-1, i (16,128 pixels) |
| `Test_LBuffWinGen` | `LBuffer_WinGen` | Self-checking: streams `Test.hex` with one `in_valid` gap, checks all 9 pixels of every interior 3x3 window (15,876 windows) |

```sh
# run from the repository root
iverilog -g2012 -o tb_fsm TestFSM.v FSM.v && vvp tb_fsm
iverilog -g2012 -o tb_lb  TestLineBuffer.v "Line Buffer.v" && vvp tb_lb
iverilog -g2012 -o tb_lbw Test_LBuffWinGen.v LBuffer_WinGen.v "Line Buffer.v" Window_Gen.v && vvp tb_lbw
```

`TestLineBuffer.v` and `Test_LBuffWinGen.v` load `Test.hex` by relative path, so run the simulator from the repository root. In Vivado XSim, add `Test.hex` to the simulation sources or set the working directory accordingly.

Python golden model (Stage 1), run from the repository root (`python` on Windows):

```sh
python -m unittest discover golden_model                              # unit tests
python golden_model/stage1_golden.py Test.hex --sweep                 # edge count per threshold
python golden_model/stage1_golden.py Test.hex -t 4 --quantify --preview
python golden_model/stage1_golden.py Test.hex -t 4 --out expected_edges.txt   # 'x y edge' stream for testbenches
```

`--grad-border none` (default) gives a 124 x 124 valid region; `zero` or `replicate` gives 126 x 126. `--cmp ge|gt` selects `d >= T` or `d > T`. `--gauss round` (default, approved) or `trunc` (comparison only).

In Vivado, add only the active design files and the testbench you need. Never add `RISCV.v` together with the individual RISC-V files (duplicate module names).

## Roadmap

| # | Item | Status |
|---|------|--------|
| 1 | Line buffer pool, 3x3 window generator | Done (column skew fixed, self-checking testbenches pass in Icarus, 2026-12-01) |
| 2 | Rework `Convolution_Engine` to multiplier-less shift-and-negate, fixed kernels, add testbench | To do |
| 3 | Rework `FSM.v` into master FSM: `x`/`y` counters, `frame_end`, no MMIO | To do |
| 4 | Image BRAM wrapper (`$readmemh`) and Stage 1 top level; fix pipeline/address alignment and borders | To do |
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

* **Pipeline alignment.** `wr_addr` starts counting when `S_COMPUTE` begins, but the line buffer (2 clocks), window generator (1) and convolution engine (3 registered stages) add latency, so outputs are not aligned with `wr_addr`. First and last rows and columns are not handled.
* **Convolution scaling.** `>>> 3` applies only for `kernel_select = 00`; other kernels are not rescaled.
* `start_pulse` and kernel inputs in the current code come from the deprecated MMIO block.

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
