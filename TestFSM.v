`timescale 1ns / 1ps

// Testbench tu kiem tra cho accelerator_fsm (master FSM sau rework)
// Kiem tra: tu chay sau reset; rd_addr lien tuc 0..N-1, (x, y) khop rd_addr; pix_valid = rd_en tre 1 clock;
// PREFILL = 2W nhip; FLUSH cho edge_last; frame_end dung 1 xung; dung o DONE, khong doc lai.
module TestFSM();

    localparam W = 128;
    localparam H = 128;
    localparam N = W * H;

    reg clk;
    reg reset;
    reg edge_last;
    wire acc_busy, acc_done, frame_end, rd_en, pix_valid;
    wire [13:0] rd_addr;
    wire [6:0]  x_cnt, y_cnt;

    integer n_read = 0, n_prefill = 0, n_frame_end = 0, errors = 0, cyc = 0, first_rd = -1;
    reg rd_en_d = 0;
    reg checking = 0;   // Chi kiem tra sau khi reset xong

    always forever #10 clk = ~clk;

    accelerator_fsm uut (.clk(clk), .reset(reset), .edge_last(edge_last),
                         .acc_busy(acc_busy), .acc_done(acc_done), .frame_end(frame_end),
                         .rd_en(rd_en), .rd_addr(rd_addr), .x_cnt(x_cnt), .y_cnt(y_cnt), .pix_valid(pix_valid));

    // Kiem tra tung nhip (lay mau truoc canh len)
    always @(negedge clk) if (checking) begin
        cyc = cyc + 1;
        if (pix_valid !== rd_en_d) begin errors = errors + 1; if (errors <= 5) $display("FAIL: pix_valid khong bang rd_en tre 1 clock (nhip %0d)", cyc); end
        if (rd_en) begin
            if (first_rd < 0) first_rd = cyc;
            if (rd_addr !== n_read || x_cnt !== n_read % W || y_cnt !== n_read / W) begin
                errors = errors + 1;
                if (errors <= 5) $display("FAIL: lan doc %0d: rd_addr=%0d x=%0d y=%0d", n_read, rd_addr, x_cnt, y_cnt);
            end
            if (uut.current_state == 3'd1) n_prefill = n_prefill + 1;
            n_read = n_read + 1;
        end
        if (frame_end) n_frame_end = n_frame_end + 1;
    end
    always @(posedge clk or posedge reset) rd_en_d <= reset ? 1'b0 : rd_en;

    initial begin
        clk = 0; reset = 0; edge_last = 0;
        #10 reset = 1; #10 reset = 0;
        checking = 1;

        // Cho doc het anh
        wait (n_read == N);
        @(negedge clk);
        if (acc_busy !== 1'b1 || acc_done !== 1'b0) begin errors = errors + 1; $display("FAIL: phai o FLUSH (busy=1, done=0) sau khi doc xong"); end
        // Gia lap pipeline: edge cuoi ra sau 300 nhip
        repeat (300) @(negedge clk);
        if (frame_end !== 1'b0 || acc_done !== 1'b0) begin errors = errors + 1; $display("FAIL: frame_end/acc_done som truoc edge_last"); end
        edge_last = 1; @(negedge clk); edge_last = 0;
        if (frame_end !== 1'b1 || acc_done !== 1'b1) begin errors = errors + 1; $display("FAIL: khong co frame_end / acc_done ngay sau edge_last"); end
        // Them 1 xung edge_last o DONE: khong duoc phat lai frame_end
        repeat (10) @(negedge clk);
        edge_last = 1; @(negedge clk); edge_last = 0;
        repeat (1000) @(negedge clk);

        if (first_rd > 3)        begin errors = errors + 1; $display("FAIL: khong tu chay sau reset (doc dau tien o nhip %0d)", first_rd); end
        if (n_read != N)         begin errors = errors + 1; $display("FAIL: doc %0d pixel, ky vong %0d (FSM doc lai sau DONE?)", n_read, N); end
        if (n_prefill != 2 * W)  begin errors = errors + 1; $display("FAIL: PREFILL = %0d nhip, ky vong %0d", n_prefill, 2 * W); end
        if (n_frame_end != 1)    begin errors = errors + 1; $display("FAIL: frame_end = %0d xung, ky vong 1", n_frame_end); end
        if (acc_done !== 1'b1 || acc_busy !== 1'b0) begin errors = errors + 1; $display("FAIL: khong dung o DONE"); end

        if (errors == 0)
            $display("PASS: TestFSM (tu chay sau reset, %0d lan doc lien tuc, PREFILL %0d, 1 xung frame_end, dung o DONE)", n_read, n_prefill);
        else
            $display("FAIL: TestFSM, %0d loi", errors);
        $finish;
    end

endmodule
