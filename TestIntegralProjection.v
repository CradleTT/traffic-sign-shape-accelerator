`timescale 1ns / 1ps

// Testbench tu kiem tra cho integral_projection_unit (Stage 2)
// Vector: golden_model/vectors/s2_edges.txt (ban do edge 124x124 moi case) va s2_features.txt
//         (sinh boi golden_model/gen_stage2_vectors.py tu golden model Stage 2).
// Voi moi case: reset, day luong edge theo raster (x, y = 2..125) co chen nhip in_valid = 0,
//   roi kiem tra max_ph, max_pv va toan bo mang P_H[0..127], P_V[0..127] qua cong doc bat dong bo.
module TestIntegralProjection();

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
    reg [6:0] in_x, in_y, rd_row, rd_col;
    wire [7:0] max_ph, max_pv, ph_out, pv_out;

    integral_projection_unit #(.IMG_WIDTH(W), .IMG_HEIGHT(H)) uut (
        .clk(clk), .reset(reset), .in_valid(in_valid), .in_edge(in_edge), .in_x(in_x), .in_y(in_y),
        .max_ph(max_ph), .max_pv(max_pv), .rd_row(rd_row), .ph_out(ph_out), .rd_col(rd_col), .pv_out(pv_out));

    always #10 clk = ~clk;

    reg [NV-1:0] emap [0:NV-1];
    integer fe, ff, r, ncase, c, xi, yi, i, k, errors, checks, gap;
    integer e_mph, e_mpv, e_xmin, e_xmax, e_ymin, e_ymax, e_n;
    integer idx, e_ph, e_pv, e_has, e_rl, e_rr;
    integer d0, d1, d2, d3, d4, d5, d6, d7, d8;

    initial begin
        clk = 0; reset = 1; in_valid = 0; in_edge = 0; in_x = 0; in_y = 0; rd_row = 0; rd_col = 0;
        errors = 0; checks = 0; gap = 0;
        fpath = tb_path("golden_model/vectors/s2_edges.txt"); fe = $fopen(fpath, "r");
        fpath = tb_path("golden_model/vectors/s2_features.txt"); ff = $fopen(fpath, "r");
        if (fe == 0 || ff == 0) begin $display("FAIL: khong mo duoc golden_model/vectors/s2_*.txt"); $finish; end
        r = $fscanf(fe, "%d\n", ncase);
        for (c = 0; c < ncase; c = c + 1) begin
            for (yi = 0; yi < NV; yi = yi + 1) r = $fscanf(fe, "%h\n", emap[yi]);
            r = $fscanf(ff, "%d %d %d %d %d %d %d\n", e_mph, e_mpv, e_xmin, e_xmax, e_ymin, e_ymax, e_n);

            // Reset roi day luong edge
            reset = 1; repeat (2) @(negedge clk); reset = 0; @(negedge clk);
            for (yi = 0; yi < NV; yi = yi + 1)
                for (xi = 0; xi < NV; xi = xi + 1) begin
                    gap = gap + 1;
                    if (gap % 37 == 0) begin in_valid = 0; @(negedge clk); end   // chen nhip trong
                    in_valid = 1; in_x = xi + 2; in_y = yi + 2; in_edge = emap[yi][xi];
                    @(negedge clk);
                end
            in_valid = 0; @(negedge clk);

            checks = checks + 2;
            if (max_ph !== e_mph || max_pv !== e_mpv) begin
                errors = errors + 1;
                $display("FAIL case %0d: max_ph=%0d (golden %0d) max_pv=%0d (golden %0d)", c, max_ph, e_mph, max_pv, e_mpv);
            end
            for (i = 0; i < 128; i = i + 1) begin
                r = $fscanf(ff, "%d %d %d %d %d %d\n", idx, e_ph, e_pv, e_has, e_rl, e_rr);
                rd_row = i; rd_col = i; #1;
                checks = checks + 2;
                if (ph_out !== e_ph || pv_out !== e_pv) begin
                    errors = errors + 1;
                    if (errors < 20) $display("FAIL case %0d i=%0d: P_H=%0d (golden %0d) P_V=%0d (golden %0d)", c, i, ph_out, e_ph, pv_out, e_pv);
                end
            end
            r = $fscanf(ff, "%d %d %d %d %d %d %d %d %d\n", d0, d1, d2, d3, d4, d5, d6, d7, d8);
            $display("case %0d: max_ph=%0d max_pv=%0d  %s", c, max_ph, max_pv, (errors == 0) ? "ok" : "co loi");
        end
        if (errors == 0)
            $display("PASS: TestIntegralProjection, %0d case, %0d phep so sanh khop golden model", ncase, checks);
        else
            $display("FAIL: TestIntegralProjection, %0d loi / %0d phep so sanh", errors, checks);
        $finish;
    end

endmodule
