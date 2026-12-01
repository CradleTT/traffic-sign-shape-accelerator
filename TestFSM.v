`timescale 1ns / 1ps

// Testbench tu kiem tra cho accelerator_fsm (phien ban hien tai, truoc khi rework o roadmap #3)
// Kiem tra: PREFILL = 2W nhip, COMPUTE = W*H - 2W nhip, acc_done = 1 xung, rd_addr cuoi = W*H.
module TestFSM();

    localparam W = 128;
    localparam H = 128;

    reg clk;
    reg   reset;
    
    reg   start_pulse;
    wire   acc_busy;
    wire   acc_done;
    
    wire   line_buf_en;    
    wire   conv_valid_in;  
    wire  [15:0] rd_addr;   
    wire  [15:0] wr_addr;

integer n_prefill = 0;
integer n_compute = 0;
integer n_done    = 0;
integer errors    = 0;
    
always forever #10 clk = ~clk;

// Dem so nhip o moi trang thai
always @(posedge clk) begin
    if (line_buf_en && !conv_valid_in) n_prefill = n_prefill + 1;
    if (conv_valid_in)                 n_compute = n_compute + 1;
    if (acc_done)                      n_done    = n_done + 1;
end

initial begin
clk = 0; reset = 0; start_pulse = 0; #10 reset = 1; #10 reset = 0;

#10 start_pulse = 1; #100 start_pulse = 0;

    // Cho xung acc_done (gioi han thoi gian de tranh treo)
    fork
        begin : wait_done
            @(posedge acc_done);
            disable timeout;
        end
        begin : timeout
            #(20 * (W * H + 1000));
            $display("FAIL: khong thay acc_done");
            disable wait_done;
        end
    join
    @(negedge clk); @(negedge clk);

    if (n_prefill !== 2 * W)       begin errors = errors + 1; $display("FAIL: PREFILL = %0d nhip, ky vong %0d", n_prefill, 2 * W); end
    if (n_compute !== W * H - 2 * W) begin errors = errors + 1; $display("FAIL: COMPUTE = %0d nhip, ky vong %0d", n_compute, W * H - 2 * W); end
    if (n_done    !== 1)           begin errors = errors + 1; $display("FAIL: acc_done = %0d xung, ky vong 1", n_done); end
    if (rd_addr   !== W * H)       begin errors = errors + 1; $display("FAIL: rd_addr cuoi = %0d, ky vong %0d", rd_addr, W * H); end
    if (acc_busy  !== 1'b0)        begin errors = errors + 1; $display("FAIL: acc_busy van = 1 sau DONE"); end

    if (errors == 0)
        $display("PASS: TestFSM (PREFILL %0d, COMPUTE %0d, 1 xung acc_done)", n_prefill, n_compute);
    else
        $display("FAIL: TestFSM, %0d loi", errors);
    $finish;
end
    
    accelerator_fsm uut (clk,
reset,
start_pulse,
acc_busy,
acc_done,

line_buf_en,
                            
conv_valid_in,
rd_addr,wr_addr);

endmodule
