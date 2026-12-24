`timescale 1ns / 1ps

// Testbench tu kiem tra cho Convolution_Engine (Gaussian cross, lam tron)
// Golden: golden_model/vectors/gauss_vectors.txt (p01 p10 p11 p12 p21 g), sinh boi gen_vectors.py
// Moi vector vao 1 nhip (1 pixel/clock); x = chi so vector de kiem tra valid/x di kem du lieu.
module TestConvolutionEngine();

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

    localparam MAXV = 4096;

    reg clk, reset, in_valid;
    reg [6:0] in_x, in_y;
    reg [3:0] p01, p10, p11, p12, p21;
    wire       out_valid;
    wire [6:0] out_x, out_y;
    wire [3:0] out_pixel;

    reg [3:0] v01 [0:MAXV-1], v10 [0:MAXV-1], v11 [0:MAXV-1], v12 [0:MAXV-1], v21 [0:MAXV-1], vg [0:MAXV-1];
    reg [8*256-1:0] fpath;   // XSim 2024.2 crash khi $fopen(tb_path(...)) long nhau: gan duong dan vao reg truoc
    integer fd, n, i, r, a, b, c, d, e, g;
    integer k = 0, errors = 0;

    always #10 clk = ~clk;

    Convolution_Engine uut (.clk(clk), .reset(reset), .in_valid(in_valid), .in_x(in_x), .in_y(in_y),
                            .p01(p01), .p10(p10), .p11(p11), .p12(p12), .p21(p21),
                            .out_valid(out_valid), .out_x(out_x), .out_y(out_y), .out_pixel(out_pixel));

    initial begin
        fpath = tb_path("golden_model/vectors/gauss_vectors.txt"); fd = $fopen(fpath, "r");
        if (fd == 0) begin $display("FAIL: khong mo duoc gauss_vectors.txt"); $finish; end
        n = 0;
        while (!$feof(fd) && n < MAXV) begin
            r = $fscanf(fd, "%d %d %d %d %d %d\n", a, b, c, d, e, g);
            if (r == 6) begin
                v01[n] = a; v10[n] = b; v11[n] = c; v12[n] = d; v21[n] = e; vg[n] = g; n = n + 1;
            end
        end
        $fclose(fd);

        clk = 0; reset = 0; in_valid = 0; in_x = 0; in_y = 0; {p01, p10, p11, p12, p21} = 0;
        #10 reset = 1; #10 reset = 0;
        for (i = 0; i < n; i = i + 1) begin
            @(negedge clk);
            in_valid = 1; in_x = i[6:0]; in_y = i[13:7];
            p01 = v01[i]; p10 = v10[i]; p11 = v11[i]; p12 = v12[i]; p21 = v21[i];
        end
        @(negedge clk); in_valid = 0;
        repeat (5) @(negedge clk);

        if (k != n) begin errors = errors + 1; $display("FAIL: %0d dau ra, ky vong %0d", k, n); end
        if (errors == 0) $display("PASS: TestConvolutionEngine, %0d vector, 0 loi", n);
        else             $display("FAIL: TestConvolutionEngine, %0d loi / %0d vector", errors, n);
        $finish;
    end

    // Dau ra phai theo dung thu tu vector, x/y khop chi so
    always @(posedge clk) begin
        #1;
        if (out_valid) begin
            if (out_pixel !== vg[k] || {out_y, out_x} !== k[13:0]) begin
                errors = errors + 1;
                if (errors <= 10)
                    $display("FAIL vector %0d: g=%0d (x=%0d y=%0d), ky vong %0d", k, out_pixel, out_x, out_y, vg[k]);
            end
            k = k + 1;
        end
    end

endmodule
