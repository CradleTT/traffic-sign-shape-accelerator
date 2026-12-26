`timescale 1ns / 1ps

// Testbench tu kiem tra cho gradient_cross_engine (|p12-p10| + |p21-p01|, so sanh nguong)
// Golden: golden_model/vectors/grad_vectors.txt (T p01 p10 p12 p21 d e), nhom theo T.
// Threshold chi doi khi pipeline da rong (giong cau hinh co dinh trong mot frame).
module TestGradientEngine();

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

    localparam MAXV = 8192;

    reg clk, reset, in_valid;
    reg [6:0] in_x, in_y;
    reg [3:0] p01, p10, p12, p21;
    reg [4:0] edge_threshold;
    wire       out_valid, edge_pixel;
    wire [6:0] out_x, out_y;
    wire [4:0] grad_mag;

    reg [4:0] vt [0:MAXV-1], vd [0:MAXV-1];
    reg [3:0] v01 [0:MAXV-1], v10 [0:MAXV-1], v12 [0:MAXV-1], v21 [0:MAXV-1];
    reg       ve [0:MAXV-1];
    integer fd, n, i, r, t, a, b, c, d, gd, ge;
    integer k = 0, errors = 0;

    always #10 clk = ~clk;

    gradient_cross_engine uut (.clk(clk), .reset(reset), .in_valid(in_valid), .in_x(in_x), .in_y(in_y),
                               .p01(p01), .p10(p10), .p12(p12), .p21(p21), .edge_threshold(edge_threshold),
                               .out_valid(out_valid), .out_x(out_x), .out_y(out_y),
                               .grad_mag(grad_mag), .edge_pixel(edge_pixel));

    initial begin
        fpath = tb_path("golden_model/vectors/grad_vectors.txt"); fd = $fopen(fpath, "r");
        if (fd == 0) begin $display("FAIL: khong mo duoc grad_vectors.txt"); $finish; end
        n = 0;
        while (!$feof(fd) && n < MAXV) begin
            r = $fscanf(fd, "%d %d %d %d %d %d %d\n", t, a, b, c, d, gd, ge);
            if (r == 7) begin
                vt[n] = t; v01[n] = a; v10[n] = b; v12[n] = c; v21[n] = d; vd[n] = gd; ve[n] = ge; n = n + 1;
            end
        end
        $fclose(fd);

        clk = 0; reset = 0; in_valid = 0; in_x = 0; in_y = 0; {p01, p10, p12, p21} = 0; edge_threshold = 0;
        #10 reset = 1; #10 reset = 0;
        for (i = 0; i < n; i = i + 1) begin
            @(negedge clk);
            if (i == 0 || vt[i] != vt[i - 1]) begin
                // Doi nguong: cho pipeline rong roi moi doi
                in_valid = 0;
                repeat (4) @(negedge clk);
                edge_threshold = vt[i];
            end
            in_valid = 1; in_x = i[6:0]; in_y = i[13:7];
            p01 = v01[i]; p10 = v10[i]; p12 = v12[i]; p21 = v21[i];
        end
        @(negedge clk); in_valid = 0;
        repeat (5) @(negedge clk);

        if (k != n) begin errors = errors + 1; $display("FAIL: %0d dau ra, ky vong %0d", k, n); end
        if (errors == 0) $display("PASS: TestGradientEngine, %0d vector (8 nguong), 0 loi", n);
        else             $display("FAIL: TestGradientEngine, %0d loi / %0d vector", errors, n);
        $finish;
    end

    always @(posedge clk) begin
        #1;
        if (out_valid) begin
            if (grad_mag !== vd[k] || edge_pixel !== ve[k] || {out_y, out_x} !== k[13:0]) begin
                errors = errors + 1;
                if (errors <= 10)
                    $display("FAIL vector %0d (T=%0d): d=%0d e=%b, ky vong d=%0d e=%b", k, vt[k], grad_mag, edge_pixel, vd[k], ve[k]);
            end
            k = k + 1;
        end
    end

endmodule
