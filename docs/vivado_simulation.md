# Simulating in Vivado (XSim)

All 11 testbenches are self-checking: each prints one `PASS: ...` or `FAIL: ...` line, and `TestTrafficSignTop` also prints `Classification Accuracy`. A `FAIL: khong mo duoc ...` line means a data file was not found, not a design error.

## Why paths used to fail

Vivado runs XSim inside `<project>.sim/sim_1/behav/xsim/`, not in the repository root, so relative paths such as `golden_model/vectors/s2_edges.txt` did not resolve. Every testbench now opens files through `tb_path()`, which tries the run directory, `../../` and the two Vivado project depths and uses the first one that contains `golden_model/stage2_golden.py`. Supported layouts:

| How you run | Run directory | Root found as |
|-------------|---------------|---------------|
| Icarus from the root | `.` | `""` |
| `sim/run_xsim.tcl` | `sim/xsim_run/` | `../../` |
| Project created in the root | `<p>.sim/sim_1/behav/xsim/` | `../../../../../` |
| `sim/create_vivado_project.tcl` (`vivado/tsa/`) | `vivado/tsa/tsa.sim/sim_1/behav/xsim/` | `../../../../../../` |

For any other project location, create it with the script or move it into one of these layouts.

## Step 0: expected data

From the repository root (Windows: `python`):

```sh
python golden_model/gen_dataset_expected.py      # writes dataset/tb_expected.txt from the local dataset/hex/
```

`golden_model/vectors/` is in the repository and only needs regenerating after a golden-model change (`gen_vectors.py`, `gen_stage2_vectors.py`).

## Option A: batch, all testbenches (recommended)

Vivado Tcl Console (GUI) or Vivado Tcl Shell:

```tcl
source {D:/CAPSTONE PROJECT/CODE/sim/run_xsim.tcl}
```

or from a command prompt in the root after `settings64.bat`: `vivado -mode batch -source sim/run_xsim.tcl`.

The script compiles (`xvlog`), elaborates (`xelab`) and runs (`xsim -R`, i.e. `run -all`) each testbench in `sim/xsim_run/`, prints the PASS/FAIL/Accuracy lines and a summary table. Logs: `sim/xsim_run/xsim_<tb>.log`. To run a subset: `set ::xsim_only {TestTrafficSignTop TestShapeDecision}` before `source`.

## Option B: GUI project

1. Tcl Console: `source {D:/CAPSTONE PROJECT/CODE/sim/create_vivado_project.tcl}`. It creates `vivado/tsa/tsa.xpr` with the 14 RTL files as design sources, the 11 testbenches as simulation sources, part `xc7k70tfbv676-1`, design top `traffic_sign_top`, simulation top `TestTrafficSignTop` and `xsim.simulate.runtime = -all`.
2. Flow Navigator > Simulation > Run Simulation > Run Behavioral Simulation.
3. Read the result in the Tcl Console (scroll up if the waveform window opened): look for `Classification Accuracy: 34 / 40 = 85.0 %` and `PASS: TestTrafficSignTop, 40 anh, ...`.
4. Another testbench: right-click it under Simulation Sources > Set as Top (or `set_property top TestShapeDecision [get_filesets sim_1]`), then relaunch.

Manual project instead of the script: add the same files, never add `archive/` files, and set Simulation Settings > Simulation > `xsim.simulate.runtime` to `-all` (the default 1000 ns stops long before the 16,435 clocks per image; `TestTrafficSignTop` needs about 13 ms of simulated time for 40 images).

## Expected results (Icarus Verilog, same testbenches)

| Testbench | Expected line |
|-----------|---------------|
| TestIntegralProjection | `PASS: TestIntegralProjection, 14 case, 3612 phep so sanh khop golden model` |
| TestExtentUnit | `PASS: TestExtentUnit, 14 case, 3936 phep so sanh khop golden model` |
| TestShapeDecision | `PASS: TestShapeDecision, 14 case, du 7 ma ...` |
| TestFSM | `PASS: TestFSM (...)` |
| TestLineBuffer | `PASS: TestLineBuffer, 16128 pixel da kiem tra, 0 loi` |
| Test_LBuffWinGen | `PASS: Test_LBuffWinGen, 15876 cua so 3x3 da kiem tra, 0 loi` |
| TestConvolutionEngine | `PASS: TestConvolutionEngine, 2005 vector, 0 loi` |
| TestGradientEngine | `PASS: TestGradientEngine, 4040 vector (8 nguong), 0 loi` |
| TestEdgePipeline | `PASS: TestEdgePipeline, 15876 pixel Gaussian + 15376 edge ...` |
| TestStage1Top | `PASS: TestStage1Top, 15376 edge ..., frame_end o nhip 16397 sau reset, 0 loi` |
| TestTrafficSignTop | `Classification Accuracy: 34 / 40 = 85.0 %` and `PASS: TestTrafficSignTop, 40 anh, RTL khop bit-exact voi golden model` |

In `TestTrafficSignTop`, lines marked `SAI` are images the classifier gets wrong (6 of 40, expected); they are not failures. A testbench fails only on a `FAIL` line, meaning RTL differs from the golden model.

Verification status: the testbenches were run with Icarus Verilog from all four layouts above; the Tcl scripts were checked with stand-in `xvlog/xelab/xsim` commands, not with a real Vivado installation.
