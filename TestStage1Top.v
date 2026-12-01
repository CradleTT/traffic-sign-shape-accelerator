`timescale 1ns / 1ps

// Testbench tu kiem tra cho stage1_top (master FSM + Image BRAM + edge pipeline)
// Golden: golden_model/vectors/test_edge.txt, test_grad.txt (T = 4, chi de kiem tra).
// Kiem tra: tu chay sau reset, luong edge (x, y, d, e) dung thu tu raster 124 x 124,
// frame_end dung 1 xung, 1 clock sau edge cuoi, khong con edge sau frame_end, dung o DONE.
module TestStage1Top();

    localparam W  = 128;
    localparam H  = 128;
    localparam NE = (W - 4) * (H - 4);
    localparam T  = 4;

    reg clk, reset;
    reg [4:0] edge_threshold;
    wire edge_valid, edge_pixel, frame_end, acc_busy, acc_done;
    wire [6:0] edge_x, edge_y;

    reg [6:0] ex [0:NE-1], ey [0:NE-1];  reg [4:0] dv [0:NE-1];  reg ev [0:NE-1];
    integer fd, r, a, b, c, ne, nd;
    integer ke = 0, errors = 0, n_edge = 0, n_frame_end = 0, cyc = 0, cyc_frame_end = -1, cyc_last_edge = -1;

    always #10 clk = ~clk;

    stage1_top #(.INIT_FILE("Test.hex")) uut (
        .clk(clk), .reset(reset), .edge_threshold(edge_threshold),
        .edge_valid(edge_valid), .edge_pixel(edge_pixel), .edge_x(edge_x), .edge_y(edge_y),
        .frame_end(frame_end), .acc_busy(acc_busy), .acc_done(acc_done));

    initial begin
        fd = $fopen("golden_model/vectors/test_grad.txt", "r"); nd = 0;
        if (fd == 0) begin $display("FAIL: khong mo duoc test_grad.txt"); $finish; end
        while (!$feof(fd) && nd < NE) begin r = $fscanf(fd, "%d %d %d\n", a, b, c); if (r == 3) begin dv[nd] = c; nd = nd + 1; end end
        $fclose(fd);
        fd = $fopen("golden_model/vectors/test_edge.txt", "r"); ne = 0;
        if (fd == 0) begin $display("FAIL: khong mo duoc test_edge.txt"); $finish; end
        while (!$feof(fd) && ne < NE) begin r = $fscanf(fd, "%d %d %d\n", a, b, c); if (r == 3) begin ex[ne] = a; ey[ne] = b; ev[ne] = c; ne = ne + 1; end end
        $fclose(fd);

        clk = 0; reset = 0; edge_threshold = T;
        #10 reset = 1; #10 reset = 0;

        // Cho acc_done (gioi han thoi gian)
        fork
            begin : wait_done
                wait (acc_done === 1'b1);
                disable timeout;
            end
            begin : timeout
                #(20 * (W * H * 2));
                $display("FAIL: khong thay acc_done");
                disable wait_done;
            end
        join
        repeat (2000) @(negedge clk);   // Dung o DONE, khong chay lai

        if (ne != NE || nd != NE)          begin errors = errors + 1; $display("FAIL: file golden thieu dong"); end
        if (ke != NE)                      begin errors = errors + 1; $display("FAIL: %0d edge_valid, ky vong %0d", ke, NE); end
        if (n_frame_end != 1)              begin errors = errors + 1; $display("FAIL: frame_end = %0d xung, ky vong 1", n_frame_end); end
        if (cyc_frame_end != cyc_last_edge + 1) begin errors = errors + 1; $display("FAIL: frame_end o nhip %0d, edge cuoi o nhip %0d", cyc_frame_end, cyc_last_edge); end
        if (acc_done !== 1'b1 || acc_busy !== 1'b0) begin errors = errors + 1; $display("FAIL: khong dung o DONE"); end

        if (errors == 0)
            $display("PASS: TestStage1Top, %0d edge (%0d edge = 1, T=%0d), frame_end o nhip %0d sau reset, 0 loi", ke, n_edge, T, cyc_frame_end);
        else
            $display("FAIL: TestStage1Top, %0d loi", errors);
        $finish;
    end

    always @(posedge clk) begin
        #1;
        cyc = cyc + 1;
        if (frame_end) begin n_frame_end = n_frame_end + 1; cyc_frame_end = cyc; end
        if (edge_valid) begin
            if (n_frame_end != 0 || ke >= NE || edge_x !== ex[ke] || edge_y !== ey[ke] ||
                uut.edges.grad_mag !== dv[ke] || edge_pixel !== ev[ke]) begin
                errors = errors + 1;
                if (errors <= 5 && ke < NE)
                    $display("FAIL edge #%0d: (%0d,%0d) d=%0d e=%b, ky vong (%0d,%0d) d=%0d e=%b", ke, edge_x, edge_y,
                             uut.edges.grad_mag, edge_pixel, ex[ke], ey[ke], dv[ke], ev[ke]);
            end
            n_edge = n_edge + edge_pixel;
            ke = ke + 1;
            cyc_last_edge = cyc;
        end
    end

endmodule
