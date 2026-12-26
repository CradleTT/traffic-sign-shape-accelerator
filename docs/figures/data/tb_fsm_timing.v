// Testbench lay du lieu (khong tu kiem tra) cho Figure 3.4: in tin hieu master FSM tung chu ky ra CSV.
// Chay tu goc repo: iverilog -g2012 -o ft docs/figures/data/tb_fsm_timing.v traffic_sign_top.v stage1_top.v stage2_top.v FSM.v image_bram.v stage1_edge_pipeline.v LBuffer_WinGen.v "Line Buffer.v" Window_Gen.v Convolution_Engine.v gradient_cross_engine.v integral_projection_unit.v multiplierless_extent_unit.v hardware_shape_decision.v
//               vvp -n ft > trace.csv  (gen_figures.py chi can cac chu ky 0..10, 250..262, 16378..16400)
`timescale 1ns/1ps
// Thu tin hieu master FSM tung nhip (sau canh len) cho Figure 3.4
module tb_fsm_timing();
  reg clk=0, reset=1; reg [4:0] thr=3;
  wire [2:0] sc; wire cv, dd, busy;
  traffic_sign_top #(.INIT_FILE("Test.hex")) uut(.clk(clk),.reset(reset),.edge_threshold(thr),
     .shape_class(sc),.class_valid(cv),.decision_done(dd),.acc_busy(busy));
  always #10 clk=~clk;
  integer cyc=0;
  initial begin
    $display("cyc,reset,state,rd_en,rd_addr,x_cnt,y_cnt,pix_valid,pixel,edge_valid,edge_x,edge_y,edge_last,frame_end,acc_busy,acc_done");
    #5; repeat(2) begin @(posedge clk); #1; dump(); end
    @(negedge clk); reset=0;
    repeat(16500) begin @(posedge clk); #1; cyc=cyc+1; dump(); end
    $finish;
  end
  task dump; begin
    $display("%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d,%0d", cyc, reset, uut.s1.fsm.current_state, uut.s1.rd_en, uut.s1.rd_addr,
      uut.s1.x_cnt, uut.s1.y_cnt, uut.s1.pix_valid, uut.s1.pixel, uut.s1.edge_valid, uut.s1.edge_x, uut.s1.edge_y, uut.s1.edge_last,
      uut.s1.frame_end, uut.s1.acc_busy, uut.s1.acc_done);
  end endtask
endmodule
