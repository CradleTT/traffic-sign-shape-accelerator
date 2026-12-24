# Stage 2 block design: parallel shape recognition

Detailed design of the Stage 2 blocks as implemented in RTL (`integral_projection_unit.v`, `multiplierless_extent_unit.v`, `hardware_shape_decision.v`, Stage 2 wrapper `stage2_top.v`, system top `traffic_sign_top.v`). The Python reference is `golden_model/stage2_golden.py` (`extract_features`, `decide`). The RTL matches it bit-exactly on the 40-image test set (Icarus, 2026-12-03).

Rules that apply to every block: no `*` or `/` in the datapath (shifts, adds, comparators only), 0 DSP, one pass over the edge stream, no edge-frame buffer, async active-high `reset`.

## 1. Top-level structure

```
                   Stage 1 (stage1_top)                                  Stage 2
 +-------------------------------------------+        +------------------------------------------------------+
 | master FSM (status management)            |        |  +-----------------------------+                     |
 |  coordinate counters (x, y), frame_end    |  edge  |  | integral projection unit    |  max_ph, max_pv     |
 | image BRAM -> line buffers -> 3x3 window  |--------+->|  P_H[y], P_V[x] (LUTRAM)    |----------+          |
 | -> Gaussian cross -> gradient cross -> T  | valid  |  +-----------------------------+  ph_out  |          |
 |                                           | x, y   |                  ^ rd_row, rd_col  pv_out v          |
 |                                           |        |  +-----------------------------+   +--------------+  |
 |                                           |--------+->| multiplierless extent unit  |-->| hardware     |--+--> shape_class[2:0]
 |                                           |        |  |  RL[y], RR[y], HAS[y]       |   | shape        |  |    class_valid
 |                               frame_end   |--------+--|  Xmin/Xmax/Ymin/Ymax, N     |   | decision     |--+--> decision_done
 +-------------------------------------------+        |  +-----------------------------+   +--------------+  |
                                                      |                  ^ rd_row (shared)      ^ start      |
                                                      +-----------------------------------------+------------+
```

* **Parallel shape recognition:** the integral projection unit and the multiplierless extent unit receive the same `edge_valid / edge_pixel / edge_x / edge_y` stream in the same clock and update in parallel. Neither waits for the other.
* **Two phases:** during the frame (about 16,384 clocks) the two units only accumulate. After `frame_end`, the hardware shape decision reads their arrays through asynchronous read ports, one address per clock. During that phase the streaming units are idle, so the arrays have no read/write conflict.
* **Shared read address:** `rd_row` addresses `P_H` (projection unit) and `RL/RR/HAS` (extent unit) together; `rd_col` addresses `P_V`.

### 1.1 Input stream from Stage 1

| Signal | Width | Meaning |
|--------|-------|---------|
| `edge_valid` | 1 | One edge sample this clock (1 pixel/clock, gaps allowed) |
| `edge_pixel` | 1 | `d >= edge_threshold` (decided `T = 3`) |
| `edge_x`, `edge_y` | 7, 7 | Original image coordinates, valid region x, y = 2..125 (124 x 124) |
| `frame_end` | 1 | One-clock pulse, one clock after the edge at (125, 125) |

The stream is raster order: x runs 2..125 inside a row, then y increments. Stage 2 detects a row end with `edge_x == X_LAST` (= `IMG_WIDTH - 3` = 125) and the first row with `edge_y == Y_FIRST` (= 2). Both are parameters, so no size is hard-coded.

## 2. Integral projection unit (`integral_projection_unit`)

### 2.1 Function

| Feature | Definition | Hardware |
|---------|------------|----------|
| `P_H[y]` | Number of edge pixels in row `y` | Row counter `row_cnt`, written into the array at the row end |
| `P_V[x]` | Number of edge pixels in column `x` | Read-modify-write of the array entry `x` on every valid pixel |
| `max_ph`, `max_pv` | Maxima of the two projections | Comparator + register, updated when an entry is written |

### 2.2 Ports and parameters

| Port | Dir | Width | Description |
|------|-----|-------|-------------|
| `clk`, `reset` | in | 1 | Clock, async active-high reset |
| `in_valid`, `in_edge` | in | 1 | Edge stream |
| `in_x`, `in_y` | in | `X_WIDTH`, `Y_WIDTH` (7) | Coordinates |
| `max_ph`, `max_pv` | out | `CNT_WIDTH` (8) | Projection maxima |
| `rd_row` / `ph_out` | in / out | 7 / 8 | Asynchronous read of `P_H` |
| `rd_col` / `pv_out` | in / out | 7 / 8 | Asynchronous read of `P_V` |

Parameters: `IMG_WIDTH`, `IMG_HEIGHT` (128), `CNT_WIDTH` = 8 (a count is at most 124), `X_LAST` = W-3, `Y_FIRST` = 2.

### 2.3 Datapath

```
row_sum = row_cnt + e                                 e = in_edge
col_sum = (in_y == Y_FIRST) ? e : P_V[in_x] + e       first row overwrites, so P_V never needs clearing

on in_valid:
    P_V[in_x] <= col_sum
    if in_x == X_LAST:  P_H[in_y] <= row_sum ; row_cnt <= 0 ; max_ph <= max(max_ph, row_sum)
    else:               row_cnt <= row_sum
    max_pv <= max(max_pv, col_sum)
```

* One 8-bit incrementer for the row, one for the column, two 8-bit comparators. No multiplier.
* `P_V` uses a read and a write of the same address in one clock (asynchronous read, synchronous write), which maps to LUTRAM (`RAM128X1D`).
* `P_H` entries of rows that are never written stay 0 (initial value). Only rows 2..125 are written.

### 2.4 Timing

| Item | Value |
|------|-------|
| Throughput | 1 edge sample / clock |
| Latency | `P_V[x]` and `max_pv` are updated in the same clock edge as the sample; `P_H[y]` and `max_ph` at the row-end sample |
| Ready for reading | The clock after the last sample (before `frame_end` is seen by the decision unit) |

## 3. Multiplierless extent unit (`multiplierless_extent_unit`)

### 3.1 Function

| Feature | Definition | Hardware |
|---------|------------|----------|
| `RL[y]` | Leftmost edge x in row `y` | First edge latched in `row_l`, written at the row end |
| `RR[y]` | Rightmost edge x in row `y` | Last edge latched in `row_r`, written at the row end |
| `HAS[y]` | Row `y` has at least one edge | `row_has` flag, written at the row end |
| `Xmin, Xmax, Ymin, Ymax`, `N_pixels` | Global bounding box and edge count | Four comparators and a counter |

The global bounding box and `N_pixels` are not used by the current decision tree, because background clutter makes them unreliable; the trimmed box from the integral projection unit is used instead. They are kept as outputs for debug and reporting. In `stage2_top` they are not connected to anything. Yosys keeps them when the hierarchy is not flattened (included in the numbers below); a flattening synthesis such as the Vivado default can remove them.

### 3.2 Ports

| Port | Dir | Width | Description |
|------|-----|-------|-------------|
| `in_valid`, `in_edge`, `in_x`, `in_y` | in | 1, 1, 7, 7 | Edge stream |
| `x_min`, `x_max`, `y_min`, `y_max` | out | 7 | Global bounding box |
| `n_pixels` | out | `$clog2(W*H+1)` = 15 | Edge pixel count |
| `rd_row` | in | 7 | Read address (shared with `P_H`) |
| `rl_out`, `rr_out`, `has_out` | out | 7, 7, 1 | Asynchronous read of `RL/RR/HAS` |

### 3.3 Datapath

```
cur_has = row_has | e
cur_l   = row_has ? row_l : in_x          keep the first edge
cur_r   = e ? in_x : row_r                take the latest edge

on in_valid:
    if in_x == X_LAST:  RL[in_y] <= cur_l ; RR[in_y] <= cur_r ; HAS[in_y] <= cur_has ; row_has <= 0
    else:               row_has <= cur_has ; row_l <= cur_l ; row_r <= cur_r
    if e: N++ ; Xmin/Xmax/Ymin/Ymax <= min/max with (in_x, in_y)
```

Only multiplexers, 7-bit comparators and one counter. Raster order makes `Ymin` the first row with an edge and `Ymax` the last, but the RTL uses comparators so it does not depend on that.

### 3.4 Timing

Same as the projection unit: 1 sample / clock, row arrays written at the row-end sample, ready the clock after the last sample.

## 4. Hardware shape decision (`hardware_shape_decision`)

### 4.1 Algorithm

1. **Background trimming by integral projection.** `thr_h = max(1, max_ph >> TRIM_SHIFT)`, `thr_v = max(1, max_pv >> TRIM_SHIFT)`. `y0` / `y1` = first / last row with `P_H >= thr_h`; `x0` / `x1` = first / last column with `P_V >= thr_v`. `W = x1 - x0 + 1`, `H = y1 - y0 + 1`.
2. **Size and aspect check.** No edge at all (`max_ph == 0`), or `W < MIN_SIZE` or `H < MIN_SIZE` -> `000` none. `W > 2H` or `H > 2W` (`<< 1`) -> `111` uncertain.
3. **Row-width samples.** For k = 1, 2, 4, 8: centre row `yc = y0 + (H >> s)` with s = 4, 3, 2, 1 (1/16, 1/8, 1/4, 1/2 of H). For rows `yc-2 .. yc+2` (clamped to `[y0, y1]`), width = `min(RR, x1) - max(RL, x0) + 1` (0 if the row has no edge or the clamped interval is empty). `r_k` = the maximum of the five widths.
4. **Decision tree.** `r/W < q/16` is tested as `(r << 4) < q*W`, where `q*W` is a sum of shifted copies of `W` for the set bits of the constant `q` (function `mul_q`, fixed adders, no multiplier):

```
(r8 << 4) <  Q_MID * W   -> 001 triangle            (narrow at mid-height)
(r1 << 4) >= Q_TOP * W   -> 011 square / rectangle  (wide near the top)
(r2 << 4) <  Q_DIA * W   -> 100 diamond             (narrow at 1/8 height)
(r4 << 4) <  Q_OCT * W   -> 101 octagon
otherwise                -> 010 circle
```

Defaults (from `golden_model/tune_decision.py`, confirmed on the 40-image set): `TRIM_SHIFT = 3`, `MIN_SIZE = 16`, `Q_MID = 13`, `Q_TOP = 11`, `Q_DIA = 7`, `Q_OCT = 14`. Example: `Q_MID * W = (W << 3) + (W << 2) + W`.

### 4.2 Ports

| Port | Dir | Width | Description |
|------|-----|-------|-------------|
| `start` | in | 1 | `frame_end` from the master FSM |
| `max_ph`, `max_pv`, `ph_out`, `pv_out` | in | 8 | From the integral projection unit |
| `rl_out`, `rr_out`, `has_out` | in | 7, 7, 1 | From the multiplierless extent unit |
| `rd_row`, `rd_col` | out | 7 | Read addresses (combinational from the state) |
| `shape_class` | out | 3 | Result |
| `class_valid` | out | 1 | One-clock pulse with the result |
| `decision_done` | out | 1 | Stays 1 after the result, until reset |

### 4.3 Control FSM

```
            start & max_ph==0 (000)
  S_IDLE ---------------------------------------------------------------+
    | start                                                             |
    v                                                                   v
  S_LO  : y0++ until P_H[y0] >= thr_h, x0++ until P_V[x0] >= thr_v    S_DONE  (holds shape_class,
    |      (rows and columns scanned in parallel, 1 address / clock)    ^       decision_done = 1)
    v                                                                   |
  S_HI  : y1-- / x1-- from the far end in the same way                  |
    |                                                                   |
    v                                                                   |
  S_CHECK : W, H < MIN_SIZE -> 000 ; aspect > 2:1 -> 111 ---------------+
    |                                                                   |
    v                                                                   |
  S_SAMPLE : kidx = 0..3, j = 0..4 (21 clocks), best = max(width)       |
    |        r1, r2, r4, r8 stored when j == 4                          |
    v                                                                   |
  S_DECIDE : comparator chain -> shape_class, class_valid pulse --------+
```

| State | `rd_row` | `rd_col` | Clocks |
|-------|----------|----------|--------|
| `S_LO` | `y0` | `x0` | max(rows skipped at the top, columns skipped at the left) + 1 |
| `S_HI` | `y1` | `x1` | max(rows skipped at the bottom, columns skipped at the right) + 1 |
| `S_SAMPLE` | `y_smp_r` = registered `clamp(yc + j - 2, y0, y1)` | - | 21 (20 samples + 1 pipeline register) |
| `S_IDLE`, `S_CHECK`, `S_DECIDE` | `y0` | `x0` | 1 each |

### 4.4 Latency

* Clocks from `frame_end` to `class_valid` = 24 + k1 + k2 when the widths are sampled, where k1 and k2 (at least 1 each) are the clocks of `S_LO` and `S_HI`.
* Measured (Icarus Verilog, 40-image set): 26 to 71 clocks, mean 40. `frame_end` is high in cycle 16,396 after reset release (TestStage1Top samples it one edge later and prints 16,397); reset to `class_valid` 16,422 to 16,467 clocks, mean 16,436.
* Upper bound: 250 clocks when one scan walks all 124 rows and the other all 124 columns and the size check then exits with `000`; 242 clocks when the full decision runs (both cases simulated with a directed testbench). 2.5 us at 100 MHz, under 2 % of the 16,384-clock frame.
* `S_SAMPLE` is a two-step pipeline: the row address is computed and registered (`y_smp_r`, `kidx_r`, `j_r`, `smp_v`), then the arrays are read and the width and maximum computed. Without this register the path did not meet 100 MHz (WNS -1.695 ns); with it, WNS is +0.842 ns (Vivado, routed, 2026-12-24).

### 4.5 Datapath widths

| Signal | Width | Reason |
|--------|-------|--------|
| `W`, `H`, `r_k`, `best` | `X_WIDTH + 1` = 8 | Up to 124 |
| `(r << 4)`, `q*W` | `X_WIDTH + 6` = 13 | 124 x 16 = 1,984 < 8,192 |
| `y_raw` (sample row + 2) | 9 | Offset by +2 so the clamp needs no signed arithmetic |

## 5. Status management and integration

* `stage2_top` wraps the three blocks, mirroring `stage1_top`: inputs `edge_valid`, `edge_pixel`, `edge_x`, `edge_y`, `frame_end`; outputs `shape_class[2:0]`, `class_valid`, `decision_done`. The shared read ports (`rd_row`, `rd_col`) and the array outputs stay inside it. `traffic_sign_top` only connects `stage1_top` to `stage2_top`.

* `accelerator_fsm` (master FSM) generates `frame_end` one clock after the last edge pixel; `hardware_shape_decision` uses it as `start`. No other handshake is needed because Stage 2 accumulates during the stream.
* One frame per reset: after the result the decision FSM stays in `S_DONE` and the master FSM stays in `DONE`. A new image needs a reset (arrays need no clearing: `P_V` is overwritten in the first row, `P_H/RL/RR/HAS` are overwritten at every row end).
* Top-level outputs: `shape_class[2:0]`, `class_valid`, `decision_done`, `acc_busy`. Input: `edge_threshold[4:0]`.

## 6. Resource estimate

From **Yosys** `synth_xilinx -family xc7` (not Vivado, 2026-12-03). Each block was synthesised on its own with all ports kept, so numbers include I/O-related logic that disappears inside the top level.

| Block | LUT (approx.) | FF | CARRY4 | LUTRAM | DSP |
|-------|---------------|----|--------|--------|-----|
| Integral projection unit | 46 + 6 MUXF7 | 24 | 6 | 8 `RAM128X1D` + 6 `RAM64M` | 0 |
| Multiplierless extent unit | 64 | 58 | 8 | 1 `RAM128X1D` + 12 `RAM64M` | 0 |
| Hardware shape decision | 346 + 17 MUXF | 93 | 52 | 0 | 0 |
| Whole `traffic_sign_top` | about 592 | about 475 | 104 | 16 `RAM128X1S` + 9 `RAM128X1D` + 18 `RAM64M` | **0** |

The decision unit is the largest block, mainly the clamp/compare logic of the sampling step and the four constant `q*W` adder chains. Vivado (routed, 2026-12-24) for the whole `traffic_sign_top`: 625 LUTs, 412 flip-flops, 2 `RAMB36`, 0 DSP.

## 7. Verification

| Level | Testbench | Result |
|-------|-----------|--------|
| Golden model | `python -m unittest discover golden_model` | Pass |
| Integral projection unit | `TestIntegralProjection`: 14 edge maps streamed with `in_valid` gaps; `max_ph`, `max_pv`, all 128 `P_H` and `P_V` entries | PASS, 3,612 comparisons (Icarus, 2026-12-03) |
| Multiplierless extent unit | `TestExtentUnit`: same 14 edge maps; global box, `N_pixels`, `HAS/RL/RR` of rows 2..125 | PASS, 3,936 comparisons (Icarus, 2026-12-03) |
| Hardware shape decision | `TestShapeDecision`: the testbench holds the golden arrays and answers the read ports; `shape_class`, `x0..y1`, `r1..r8`, one `class_valid` pulse, `decision_done` held | PASS, 14 cases covering all 7 codes (Icarus, 2026-12-24) |
| System | `TestTrafficSignTop` (all 40 test images): `shape_class` and the internal features `x0, x1, y0, y1, r1, r2, r4, r8` compared with the golden model | PASS, bit-exact; 34 / 40 = 85.0 % correct (XSim and Icarus, 2026-12-24) |

Unit test vectors come from `golden_model/gen_stage2_vectors.py` (`golden_model/vectors/s2_edges.txt`, `s2_features.txt`). The 14 cases are: `Test.hex` at T = 3, an empty frame, a small object, a flat bar and a tall bar (`000` paths), a long rectangle (`111`), thick-outline triangle, circle, square, diamond, regular octagon and cut-corner octagon, random noise (30 %) and an all-edge frame (counter maximum 124). The drawn shapes only exercise the blocks; accuracy is measured on real images.

A regular drawn octagon is classified as circle by the golden model and the RTL (`r4` = 0.94 `W`, above `Q_OCT/16`); the cut-corner octagon covers the `101` branch. This matches the small circle/octagon margin noted in section 8.

Fault injection (2026-12-03), each caught by its unit testbench: `P_V` not cleared on the first row (1,115 mismatches), `RL` taking the latest instead of the first edge (1,011 mismatches), `Q_OCT` 14 -> 13 (1 case), and removing the `W < MIN_SIZE` or the `H < MIN_SIZE` check (1 case each).

## 8. Limits

* The design assumes a plain background around the sign. Textured backgrounds give edges everywhere, so the trimmed box and the row extents cover the whole frame (about 56 % on all 80 collected images). See README "Known issues".
* The smallest threshold margin is 0.14/16 of `W` (circle vs octagon), so a few images sit close to a decision boundary.
* Column extents (`CT[x]`, `CB[x]`) were analysed but are not implemented, because the decision tree does not use them.
