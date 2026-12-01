`timescale 1ns / 1ps

module TestFSM();

    reg clk;
    reg   reset;
    
    reg   start_pulse;
    wire   acc_busy;
    wire   acc_done;
    
    wire   line_buf_en;    
    wire   conv_valid_in;  
    wire  [15:0] rd_addr;   
    wire  [15:0] wr_addr;
    
    
    
always forever #10 clk = ~clk;

initial begin
clk = 0; reset = 0; start_pulse = 0; #10 reset = 1; #10 reset = 0;

#10 start_pulse = 1; #100 start_pulse = 0;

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
