`timescale 1ns / 1ps

// Testbench tu kiem tra cho line_buffer_pool
// Golden: chinh anh Test.hex. Voi pixel thu j (moi xung out_valid), ky vong:
//   lb2 = img[j], lb1 = img[j - W], lb0 = img[j - 2W]  (cung cot, j >= 2W)
module TestLineBuffer();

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

    localparam W = 128;
    localparam H = 128;
    localparam N = W * H;

    reg                  clk;
    reg                  rst;
    reg                  in_valid;  
    reg   [3:0] in_pixel;  
    
    reg [3:0] image_mem [0:N-1];
    
    wire   out_valid; 
    wire  [3:0] lb0_pixel; 
    wire  [3:0] lb1_pixel; 
    wire  [3:0] lb2_pixel;

integer i;
integer j      = 0;   // Chi so pixel tuong ung voi xung out_valid hien tai
integer errors = 0;
integer checks = 0;

always forever #10 clk = ~clk;

initial begin

$readmemh(tb_path("Test.hex"), image_mem);

clk = 0; rst = 0; in_valid = 0; in_pixel=0;
#10 rst = 1; #10 rst = 0;

    for (i = 0; i < N; i = i + 1) begin
        @(negedge clk);
        in_pixel = image_mem[i];
        // Chen 1 nhip nghi o giua hang 50 de kiem tra valid co khoang trong
        in_valid = 1;
        if (i == 50 * W + 17) begin
            in_valid = 0;
            @(negedge clk);
            in_valid = 1;
        end
    end
    @(negedge clk); in_valid = 0;
    repeat (5) @(negedge clk);

    if (j != N) begin
        $display("FAIL: so xung out_valid = %0d, ky vong %0d", j, N);
        errors = errors + 1;
    end
    if (errors == 0)
        $display("PASS: TestLineBuffer, %0d pixel da kiem tra, 0 loi", checks);
    else
        $display("FAIL: TestLineBuffer, %0d loi / %0d lan kiem tra", errors, checks);
    $finish;
end

// Kiem tra moi khi line buffer bao du lieu hop le
always @(posedge clk) begin
    #1;
    if (out_valid) begin
        if (j >= 2 * W) begin
            checks = checks + 1;
            if (lb2_pixel !== image_mem[j] || lb1_pixel !== image_mem[j - W] || lb0_pixel !== image_mem[j - 2 * W]) begin
                errors = errors + 1;
                if (errors <= 10)
                    $display("FAIL j=%0d (y=%0d x=%0d): lb0=%h lb1=%h lb2=%h, ky vong %h %h %h", j, j / W, j % W,
                             lb0_pixel, lb1_pixel, lb2_pixel, image_mem[j - 2 * W], image_mem[j - W], image_mem[j]);
            end
        end
        j = j + 1;
    end
end

line_buffer_pool uut ( clk, rst,
                       in_valid, in_pixel, out_valid, 
                       lb0_pixel,lb1_pixel,lb2_pixel);

endmodule
