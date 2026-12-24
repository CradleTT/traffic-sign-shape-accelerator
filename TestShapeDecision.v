`timescale 1ns / 1ps

// Testbench tu kiem tra cho hardware_shape_decision (Stage 2), tach rieng khoi hai khoi tich luy:
// testbench giu san mang P_H, P_V, RL, RR, HAS (lay tu golden model) va tra loi cong doc bat dong bo
// rd_row / rd_col giong integral projection unit va multiplierless extent unit.
// Vector: golden_model/vectors/s2_features.txt (golden_model/gen_stage2_vectors.py).
// Kiem tra moi case:
//   - shape_class bang golden model; x0, x1, y0, y1, r1, r2, r4, r8 bit-exact (neu golden co tinh)
//   - class_valid la xung dung 1 nhip, decision_done giu 1, ket qua co trong < 400 nhip sau start
// Cac case phu du 7 ma: 000 (khong edge, qua nho), 111, 001, 010, 011, 100, 101.
module TestShapeDecision();

    // Tim thu muc goc repo truoc khi mo file du lieu (Test.hex, golden_model/, dataset/).
    // Dau hieu goc repo: golden_model/stage2_golden.py (Vivado co the chep Test.hex vao thu muc xsim).
    //   ""                  : chay tu goc repo (iverilog, xsim batch)
    //   "../../"            : sim/xsim_run (sim/run_xsim.tcl)
    //   "../../../../../"   : project Vivado tao truc tiep trong thu muc goc
    //   "../../../../../../": project Vivado vivado/<ten>/ (sim/create_vivado_project.tcl)
    //   Thu muc chay cua xsim trong project: <ten>.sim/sim_1/behav/xsim
    function [8*256-1:0] tb_path;
        input [8*128-1:0] rel;
        reg [8*256-1:0] p;
        integer f;
        begin
            $sformat(p, "%0s", rel);
            f = $fopen("golden_model/stage2_golden.py", "r");
            if (f == 0) begin $sformat(p, "../../%0s", rel); f = $fopen("../../golden_model/stage2_golden.py", "r"); end
            if (f == 0) begin $sformat(p, "../../../../../%0s", rel); f = $fopen("../../../../../golden_model/stage2_golden.py", "r"); end
            if (f == 0) begin $sformat(p, "../../../../../../%0s", rel); f = $fopen("../../../../../../golden_model/stage2_golden.py", "r"); end
            if (f != 0) $fclose(f);
            tb_path = p;
        end
    endfunction

    reg [8*256-1:0] fpath;   // XSim 2024.2 crash khi $fopen(tb_path(...)) long nhau: gan duong dan vao reg truoc

    localparam W = 128, H = 128, TMAX = 400;

    reg clk, reset, start;
    reg [7:0] max_ph, max_pv;
    wire [6:0] rd_row, rd_col;
    wire [2:0] shape_class;
    wire class_valid, decision_done;

    reg [7:0] ph [0:H-1];
    reg [7:0] pv [0:W-1];
    reg [6:0] rl [0:H-1];
    reg [6:0] rr [0:H-1];
    reg       hs [0:H-1];

    hardware_shape_decision #(.IMG_WIDTH(W), .IMG_HEIGHT(H)) uut (
        .clk(clk), .reset(reset), .start(start),
        .max_ph(max_ph), .max_pv(max_pv), .ph_out(ph[rd_row]), .pv_out(pv[rd_col]),
        .rd_col(rd_col), .rd_row(rd_row),
        .rl_out(rl[rd_row]), .rr_out(rr[rd_row]), .has_out(hs[rd_row]),
        .shape_class(shape_class), .class_valid(class_valid), .decision_done(decision_done));

    always #10 clk = ~clk;

    integer ff, fe, r, ncase, c, i, errors, cyc, pulses, hist;
    integer e_mph, e_mpv, e_xmin, e_xmax, e_ymin, e_ymax, e_n;
    integer idx, e_ph, e_pv, e_has, e_rl, e_rr;
    integer gc, ex0, ex1, ey0, ey1, er1, er2, er4, er8;
    reg [6:0] seen;   // bit k = da gap ma k
    reg ok;

    initial begin
        clk = 0; reset = 1; start = 0; max_ph = 0; max_pv = 0;
        errors = 0; seen = 0;
        fpath = tb_path("golden_model/vectors/s2_edges.txt"); fe = $fopen(fpath, "r");
        fpath = tb_path("golden_model/vectors/s2_features.txt"); ff = $fopen(fpath, "r");
        if (fe == 0 || ff == 0) begin $display("FAIL: khong mo duoc golden_model/vectors/s2_*.txt"); $finish; end
        r = $fscanf(fe, "%d\n", ncase);
        $fclose(fe);
        for (c = 0; c < ncase; c = c + 1) begin
            r = $fscanf(ff, "%d %d %d %d %d %d %d\n", e_mph, e_mpv, e_xmin, e_xmax, e_ymin, e_ymax, e_n);
            for (i = 0; i < 128; i = i + 1) begin
                r = $fscanf(ff, "%d %d %d %d %d %d\n", idx, e_ph, e_pv, e_has, e_rl, e_rr);
                ph[i] = e_ph; pv[i] = e_pv; hs[i] = e_has; rl[i] = e_rl; rr[i] = e_rr;
            end
            r = $fscanf(ff, "%d %d %d %d %d %d %d %d %d\n", gc, ex0, ex1, ey0, ey1, er1, er2, er4, er8);
            max_ph = e_mph; max_pv = e_mpv;

            reset = 1; repeat (2) @(negedge clk); reset = 0; @(negedge clk);
            // start = xung frame_end 1 nhip
            start = 1; @(negedge clk); start = 0;
            cyc = 1; pulses = 0;
            while (decision_done !== 1'b1 && cyc < TMAX) begin
                if (class_valid === 1'b1) pulses = pulses + 1;
                @(negedge clk); cyc = cyc + 1;
            end
            if (class_valid === 1'b1) pulses = pulses + 1;
            // Theo doi them 20 nhip: class_valid khong duoc lap lai, decision_done phai giu
            hist = 0;
            repeat (20) begin
                @(negedge clk);
                if (class_valid === 1'b1) pulses = pulses + 1;
                if (decision_done !== 1'b1) hist = hist + 1;
            end

            ok = (cyc < TMAX) && (pulses == 1) && (hist == 0) && (shape_class === gc[2:0]);
            if (ex0 >= 0 && (uut.x0 !== ex0 || uut.x1 !== ex1 || uut.y0 !== ey0 || uut.y1 !== ey1)) ok = 0;
            if (er1 >= 0 && (uut.r1 !== er1 || uut.r2 !== er2 || uut.r4 !== er4 || uut.r8 !== er8)) ok = 0;
            if (!ok) begin
                errors = errors + 1;
                $display("FAIL case %0d: class=%b (golden %b) x0=%0d x1=%0d y0=%0d y1=%0d r=%0d,%0d,%0d,%0d (golden %0d %0d %0d %0d r=%0d,%0d,%0d,%0d) nhip=%0d xung=%0d",
                         c, shape_class, gc[2:0], uut.x0, uut.x1, uut.y0, uut.y1, uut.r1, uut.r2, uut.r4, uut.r8,
                         ex0, ex1, ey0, ey1, er1, er2, er4, er8, cyc, pulses);
            end
            seen[gc[2:0]] = 1'b1;
            $display("case %0d: shape_class=%b sau %0d nhip  %s", c, shape_class, cyc, ok ? "ok" : "SAI");
        end
        if (seen !== 7'b0111111 || errors != 0)
            $display("FAIL: TestShapeDecision, %0d case sai, cac ma da phu = %b", errors, seen);
        else
            $display("PASS: TestShapeDecision, %0d case, du 7 ma 000/001/010/011/100/101/111, bit-exact voi golden model", ncase);
        $finish;
    end

endmodule
