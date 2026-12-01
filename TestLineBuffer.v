`timescale 1ns / 1ps

// Testbench tu kiem tra cho line_buffer_pool
// Golden: chinh anh Test.hex. Voi pixel thu j (moi xung out_valid), ky vong:
//   lb2 = img[j], lb1 = img[j - W], lb0 = img[j - 2W]  (cung cot, j >= 2W)
module TestLineBuffer();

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

$readmemh("Test.hex", image_mem);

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
