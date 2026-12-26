`timescale 1ns / 1ps

// Testbench tu kiem tra cho LBuffer_WinGen (line buffer pool + 3x3 shift register)
// Golden: chinh anh Test.hex. Voi pixel thu j = (y, x) (moi xung win_valid), ky vong
// cua so 3x3 co tam (y-1, x-1):  p[r][c] = img[(y-2+r)*W + (x-2+c)]
// Chi kiem tra cua so day du ben trong anh: y >= 2 va x >= 2 (126 x 126 cua so).
module Test_LBuffWinGen();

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
    reg                  reset;
    reg                  in_valid;  
    reg [3:0]            in_pixel;  
    
    reg [3:0] image_mem [0:N-1];
    
    wire  [3:0] p00, p01, p02;
    wire  [3:0] p10, p11, p12;
    wire  [3:0] p20, p21, p22;
    wire        win_valid;

integer i;
integer j      = 0;   // Chi so pixel ung voi xung win_valid hien tai
integer errors = 0;
integer checks = 0;
integer y, x, b;

always forever #10 clk = ~clk;

initial begin

$readmemh(tb_path("Test.hex"), image_mem);

clk = 0; reset = 0; in_valid = 0; in_pixel=0;
#10 reset = 1; #10 reset = 0;

    for (i = 0; i < N; i = i + 1) begin
        @(negedge clk);
        in_pixel = image_mem[i];
        in_valid = 1;
        // Chen 1 nhip nghi de kiem tra pipeline voi valid co khoang trong
        if (i == 70 * W + 33) begin
            in_valid = 0;
            @(negedge clk);
            in_valid = 1;
        end
    end
    @(negedge clk); in_valid = 0;
    repeat (5) @(negedge clk);

    if (j != N) begin
        $display("FAIL: so xung win_valid = %0d, ky vong %0d", j, N);
        errors = errors + 1;
    end
    if (checks != (H - 2) * (W - 2)) begin
        $display("FAIL: so cua so da kiem tra = %0d, ky vong %0d", checks, (H - 2) * (W - 2));
        errors = errors + 1;
    end
    if (errors == 0)
        $display("PASS: Test_LBuffWinGen, %0d cua so 3x3 da kiem tra, 0 loi", checks);
    else
        $display("FAIL: Test_LBuffWinGen, %0d loi / %0d cua so", errors, checks);
    $finish;
end

// So sanh tung o cua so voi anh goc
always @(posedge clk) begin
    #1;
    if (win_valid) begin
        y = j / W;
        x = j % W;
        if (y >= 2 && x >= 2) begin
            checks = checks + 1;
            b = (y - 2) * W + (x - 2);   // Goc tren-trai cua cua so
            if (p00 !== image_mem[b]         || p01 !== image_mem[b + 1]         || p02 !== image_mem[b + 2]         ||
                p10 !== image_mem[b + W]     || p11 !== image_mem[b + W + 1]     || p12 !== image_mem[b + W + 2]     ||
                p20 !== image_mem[b + 2 * W] || p21 !== image_mem[b + 2 * W + 1] || p22 !== image_mem[b + 2 * W + 2]) begin
                errors = errors + 1;
                if (errors <= 10)
                    $display("FAIL tam (y=%0d x=%0d): %h%h%h/%h%h%h/%h%h%h ky vong %h%h%h/%h%h%h/%h%h%h", y - 1, x - 1,
                             p00, p01, p02, p10, p11, p12, p20, p21, p22,
                             image_mem[b], image_mem[b + 1], image_mem[b + 2],
                             image_mem[b + W], image_mem[b + W + 1], image_mem[b + W + 2],
                             image_mem[b + 2 * W], image_mem[b + 2 * W + 1], image_mem[b + 2 * W + 2]);
            end
        end
        j = j + 1;
    end
end

LBuffer_WinGen uut (   clk, reset, in_valid, in_pixel, 
                       p00, p01, p02, p10, p11, p12, p20, p21, p22, win_valid);

endmodule
