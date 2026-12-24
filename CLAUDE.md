# CLAUDE.md

Guidance for AI agents working in this repository. Keep this file and `README.md` accurate: update them in the same change whenever architecture, file status or the roadmap changes.

## Project

**Design and Implementation of a Accelerator Traffic Sign Shape Recognition System.** Standalone, pure-hardware Verilog accelerator (no CPU, no RISC-V, no MMIO). A master FSM streams a 128 x 128, 4-bit image in raster order through:

1. **Stage 1:** Image BRAM -> line buffer pool -> 3x3 window generator (shift registers) -> approximate multiplierless cross-mask convolution engine -> `edge_pixel, valid, x, y`.
2. **Stage 2 (parallel shape recognition, one pass):** Integral Projection Unit (`P_H[y]`, `P_V[x]`) + Multiplierless Extent Unit (per-row `RL[y]/RR[y]/HAS[y]` used by the decision; global `Xmin/Xmax/Ymin/Ymax`, `N_pixels` kept for debug only) -> hardwired decision tree on `frame_end` -> `shape_class[2:0]` (`000` none, `001` triangle, `010` circle, `011` square/rect, `100` diamond, `101` octagon, `110` reserved, `111` uncertain).

Goals: 1 pixel/clock, **0 DSP**, low LUT/FF/BRAM/power, compared against a CPU-based approach. Target tool: Xilinx Vivado; part Kintex-7 `xc7k70tfbv676-1` clock 100 MHz. Full detail, roadmap and known issues are in `README.md`. The original architecture notes (Vietnamese, with paper references) are kept outside the repository by the author.

Confirmed scope: one sign per frame; "parallel" means the integral projection unit and multiplierless extent unit run in parallel, not multi-sign. Keywords (use these exact terms in code and docs): approximate calculating, hardware accelerator, integral projection unit, multiplierless extent, approximate multiplierless convolution engine, hardware shape decision, parallel shape recognition, shift register (3x3 window grid), status management (master FSM), coordinate counters (x, y) / bo dem toa do (x, y).

## File status (active files in root, retired code in `archive/`)

* **Active:** `traffic_sign_top.v` (= `stage1_top` + `stage2_top`), `stage2_top.v`, `integral_projection_unit.v`, `multiplierless_extent_unit.v`, `hardware_shape_decision.v`, `TestTrafficSignTop.v`, `TestIntegralProjection.v`, `TestExtentUnit.v`, `TestShapeDecision.v`, `stage1_top.v`, `FSM.v`, `image_bram.v`, `Line Buffer.v`, `Window_Gen.v`, `LBuffer_WinGen.v`, `Convolution_Engine.v`, `gradient_cross_engine.v`, `stage1_edge_pipeline.v`, `TestFSM.v`, `TestStage1Top.v`, `TestLineBuffer.v`, `Test_LBuffWinGen.v`, `TestConvolutionEngine.v`, `TestGradientEngine.v`, `TestEdgePipeline.v`, `Test.hex`, `sim/run_xsim.tcl` (batch XSim, all testbenches), `sim/create_vivado_project.tcl` (Vivado GUI project in `vivado/tsa/`), `timing.xdc` (100 MHz clock constraint; the project script does not add it, add it by hand).
  * `golden_model/stage1_golden.py`, `golden_model/stage2_golden.py` (+ `test_stage*_golden.py`): Python golden model for Stage 1 and Stage 2 (`decide()` = hardware shape decision, `DECISION_PARAMS` = RTL parameters). RTL testbenches compare against its output. `golden_model/gen_dataset_expected.py` writes `dataset/tb_expected.txt` for `TestTrafficSignTop`. `golden_model/gen_vectors.py` regenerates `golden_model/vectors/` (Stage 1); `golden_model/gen_stage2_vectors.py` regenerates `golden_model/vectors/s2_*.txt` (Stage 2 unit tests).
  * Roadmap items 1 to 9 are complete (Stage 1, Stage 2, system top, self-checking TBs; 34 / 40 on the clean-background test set, bit-exact with golden; textured backgrounds are out of scope, see README). Item 10 is in progress: Vivado implementation meets 100 MHz (WNS +0.842 ns, 625 LUT, 412 FF, 2 RAMB36, 0 DSP, 2026-12-24). Next: accurate power and the CPU comparison.
  * `dataset/` (labeled GTSRB/VNTS `.hex` images) is local only: never commit or push it.
* **Archived in `archive/` (deprecated, do not extend, fix or build):** `MMIO.v`, `tb_MMIO.v`, `Top_Module.v`, `RISCV.v`, `Program_Counter.v`, `PcPlus4.v`, `Adder.v`, `PC_Source.v`, `Instruction_Memory.v`, `Control_Unit.v`, `ALU_Control.v`, `ALU_Unit.v`, `Immediate_Generator.v`, `Register_File.v`, `Data_Memory.v`, `Mux1.v`, `Mux2.v`, `Mux3.v`.
* Never delete, move or rename files without asking. Archived files stay in `archive/` unless the user asks to delete them.
* Never compile `archive/RISCV.v` together with the split RISC-V files (duplicate module names).

## Conventions

* Verilog-2005 style, synthesisable, Vivado-friendly (infer BRAM/SRL for line buffers and projection arrays).
* **Approximate calculating is intentional.** Every approximation (4-bit pixels, cross mask, power-of-two kernels, `>>>3`, shift-add thresholds) must be quantified against the Python golden model before it is accepted; never silently make a block exact or more approximate.
* **Parallel shape recognition:** The integral projection unit and multiplierless extent unit consume the same `edge_pixel` stream concurrently in one pass with no edge-frame storage; do not serialise them or add a frame buffer.
* **No `*` or `/` in datapath logic.** Use shifts, negation, adds and comparators. Fractions become shift-add inequalities (for example `0.75*W*H` = `(W*H)>>1 + (W*H)>>2`, where `W*H` itself is computed by shift-add or a counter). Report any unavoidable multiplier.
* Pixels are **4-bit unsigned** (0 to 15). Saturate to [0, 15]. Image size via `IMG_WIDTH` / `IMG_HEIGHT` parameters (128 x 128); do not hard-code sizes.
* Streaming, 1 pixel/clock. Carry `valid`, `x`, `y` alongside data and keep pipeline latency explicit and documented per stage.
* Async active-high `reset` is the existing style (`always @(posedge clk or posedge reset)`); stay consistent within the design.
* Keep the existing module and signal names (`accelerator_fsm`, `line_buffer_pool`, `window_generator_3x3`, `Convolution_Engine`, `p00..p22`, `edge_pixel`, `frame_end`, `shape_class`). New modules: `snake_case` module names match the existing mix; one module per file, file name = module purpose.
* Source comments are in **Vietnamese**; keep that for code comments. Docs (README, CLAUDE.md) are in English.
* Use ASCII in new files where possible; do not rewrite existing Vietnamese comments.
* Keep changes small and surgical. Do not refactor unrelated modules.

## Verification

* Every new or reworked module gets a testbench in the same style (`Test*.v` / `tb_*.v`, 20 ns clock). Prefer **self-checking** testbenches with `$display` PASS/FAIL against a Python golden model over waveform-only checks.
* Run with Icarus Verilog if available, otherwise say it was not run (no simulator is confirmed installed on this PC; check before claiming a result):

```sh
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
python golden_model/gen_dataset_expected.py   # needs local dataset/
iverilog -g2012 -o tb_sys TestTrafficSignTop.v traffic_sign_top.v stage1_top.v FSM.v image_bram.v stage1_edge_pipeline.v Convolution_Engine.v gradient_cross_engine.v LBuffer_WinGen.v "Line Buffer.v" Window_Gen.v stage2_top.v integral_projection_unit.v multiplierless_extent_unit.v hardware_shape_decision.v && vvp tb_sys
```

* All testbenches above are self-checking, end with `$finish` and print `PASS`/`FAIL`.
* Golden model: `python -m unittest discover golden_model` and `python golden_model/stage1_golden.py Test.hex --sweep` (see README Simulation).
* Testbenches open data files through `tb_path()` (finds the repository root from the root, `sim/xsim_run/` or a Vivado `.sim/sim_1/behav/xsim/` directory); keep that function in new testbenches that read files. Vivado steps: `docs/vivado_simulation.md`.
* Be honest about verification: state exactly what was simulated, synthesised or only read.

## Working agreement

* This is a git repository hosted on GitHub (`traffic-sign-shape-accelerator`, public). Commit and push only when the user asks. Never commit secrets or personal paths. Keep commit author email as the GitHub noreply address.
* Windows 11; use `python`, not `python3`. Python 3.13 is installed.
* Default model is Sonnet 5.5. Use Opus 5.5 (Agent with `model: "opus"`) only for complex investigations, such as pipeline timing or alignment analysis and threshold design.
* For decisions that are the user's (FPGA board, thresholds, removing deprecated files), ask or record them as open decisions in the README; do not guess.
* The author keeps a private, git-ignored `CLAUDE_APP_INSTRUCTIONS.md` (Claude App Project instructions). It is not part of the repository. Mention to the user when scope, architecture, keywords or open decisions change so they can update it.
* After finishing a roadmap item, update the README roadmap table and "Code status" in the same turn.
