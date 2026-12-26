`timescale 1ns / 1ps

// Testbench tu kiem tra cho multiplierless_extent_unit (Stage 2)
// Vector: golden_model/vectors/s2_edges.txt va s2_features.txt (golden_model/gen_stage2_vectors.py).
// Voi moi case: reset, day luong edge theo raster (co chen nhip in_valid = 0), roi kiem tra
//   Xmin, Xmax, Ymin, Ymax, N_pixels va mang HAS[y], RL[y], RR[y] (RL/RR chi so khi HAS = 1).
module TestExtentUnit();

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

    localparam W = 128, H = 128, NV = 124;

    reg clk, reset;
    reg in_valid, in_edge;
    reg [6:0] in_x, in_y, rd_row;
    wire [6:0] x_min, x_max, y_min, y_max, rl_out, rr_out;
    wire [14:0] n_pixels;
    wire has_out;

    multiplierless_extent_unit #(.IMG_WIDTH(W), .IMG_HEIGHT(H)) uut (
        .clk(clk), .reset(reset), .in_valid(in_valid), .in_edge(in_edge), .in_x(in_x), .in_y(in_y),
        .x_min(x_min), .x_max(x_max), .y_min(y_min), .y_max(y_max), .n_pixels(n_pixels),
        .rd_row(rd_row), .rl_out(rl_out), .rr_out(rr_out), .has_out(has_out));

    always #10 clk = ~clk;

    reg [NV-1:0] emap [0:NV-1];
    integer fe, ff, r, ncase, c, xi, yi, i, errors, checks, gap, err0;
    integer e_mph, e_mpv, e_xmin, e_xmax, e_ymin, e_ymax, e_n;
    integer idx, e_ph, e_pv, e_has, e_rl, e_rr;
    integer d0, d1, d2, d3, d4, d5, d6, d7, d8;

    initial begin
        clk = 0; reset = 1; in_valid = 0; in_edge = 0; in_x = 0; in_y = 0; rd_row = 0;
        errors = 0; checks = 0; gap = 0;
        fpath = tb_path("golden_model/vectors/s2_edges.txt"); fe = $fopen(fpath, "r");
        fpath = tb_path("golden_model/vectors/s2_features.txt"); ff = $fopen(fpath, "r");
        if (fe == 0 || ff == 0) begin $display("FAIL: khong mo duoc golden_model/vectors/s2_*.txt"); $finish; end
        r = $fscanf(fe, "%d\n", ncase);
        for (c = 0; c < ncase; c = c + 1) begin
            err0 = errors;
            for (yi = 0; yi < NV; yi = yi + 1) r = $fscanf(fe, "%h\n", emap[yi]);
            r = $fscanf(ff, "%d %d %d %d %d %d %d\n", e_mph, e_mpv, e_xmin, e_xmax, e_ymin, e_ymax, e_n);

            reset = 1; repeat (2) @(negedge clk); reset = 0; @(negedge clk);
            for (yi = 0; yi < NV; yi = yi + 1)
                for (xi = 0; xi < NV; xi = xi + 1) begin
                    gap = gap + 1;
                    if (gap % 29 == 0) begin in_valid = 0; @(negedge clk); end   // chen nhip trong
                    in_valid = 1; in_x = xi + 2; in_y = yi + 2; in_edge = emap[yi][xi];
                    @(negedge clk);
                end
            in_valid = 0; @(negedge clk);

            // Khung bao toan cuc va so pixel edge
            checks = checks + 1;
            if (n_pixels !== e_n) begin
                errors = errors + 1; $display("FAIL case %0d: N_pixels=%0d (golden %0d)", c, n_pixels, e_n);
            end
            if (e_n > 0) begin
                checks = checks + 4;
                if (x_min !== e_xmin || x_max !== e_xmax || y_min !== e_ymin || y_max !== e_ymax) begin
                    errors = errors + 1;
                    $display("FAIL case %0d: bbox x=%0d..%0d y=%0d..%0d (golden x=%0d..%0d y=%0d..%0d)",
                             c, x_min, x_max, y_min, y_max, e_xmin, e_xmax, e_ymin, e_ymax);
                end
            end
            // Mang mep dong (cac dong 2..125 duoc ghi; dong ngoai vung hop le khong dung)
            for (i = 0; i < 128; i = i + 1) begin
                r = $fscanf(ff, "%d %d %d %d %d %d\n", idx, e_ph, e_pv, e_has, e_rl, e_rr);
                if (i >= 2 && i <= 125) begin
                    rd_row = i; #1;
                    checks = checks + 1;
                    if (has_out !== e_has[0]) begin
                        errors = errors + 1;
                        if (errors < 20) $display("FAIL case %0d y=%0d: HAS=%0d (golden %0d)", c, i, has_out, e_has);
                    end else if (e_has) begin
                        checks = checks + 2;
                        if (rl_out !== e_rl || rr_out !== e_rr) begin
                            errors = errors + 1;
                            if (errors < 20) $display("FAIL case %0d y=%0d: RL=%0d RR=%0d (golden %0d %0d)", c, i, rl_out, rr_out, e_rl, e_rr);
                        end
                    end
                end
            end
            r = $fscanf(ff, "%d %d %d %d %d %d %d %d %d\n", d0, d1, d2, d3, d4, d5, d6, d7, d8);
            $display("case %0d: N=%0d bbox x=%0d..%0d y=%0d..%0d  %s", c, n_pixels, x_min, x_max, y_min, y_max,
                     (errors == err0) ? "ok" : "co loi");
        end
        if (errors == 0)
            $display("PASS: TestExtentUnit, %0d case, %0d phep so sanh khop golden model", ncase, checks);
        else
            $display("FAIL: TestExtentUnit, %0d loi / %0d phep so sanh", errors, checks);
        $finish;
    end

endmodule
