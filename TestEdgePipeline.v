`timescale 1ns / 1ps

// Testbench tu kiem tra cho stage1_edge_pipeline (Gaussian cross -> Gradient cross -> threshold)
// Stream Test.hex (co 2 khoang trong in_valid), so sanh theo thu tu raster voi golden model:
//   golden_model/vectors/test_gauss.txt  x y g   (126 x 126, tin hieu noi bo uut.g_*)
//   golden_model/vectors/test_grad.txt   x y d   (124 x 124, uut.grad_mag)
//   golden_model/vectors/test_edge.txt   x y e   (124 x 124, edge_pixel voi T = 4, chi de kiem tra)
module TestEdgePipeline();

    localparam W = 128;
    localparam H = 128;
    localparam N = W * H;
    localparam NG = (W - 2) * (H - 2);
    localparam NE = (W - 4) * (H - 4);
    localparam T  = 4;    // Phai trung voi -t khi chay gen_vectors.py

    reg clk, reset, in_valid;
    reg [3:0] in_pixel;
    reg [4:0] edge_threshold;
    wire       edge_valid, edge_pixel;
    wire [6:0] edge_x, edge_y;

    reg [3:0] image_mem [0:N-1];
    reg [6:0] gx [0:NG-1], gy [0:NG-1];  reg [3:0] gv [0:NG-1];
    reg [6:0] ex [0:NE-1], ey [0:NE-1];  reg [4:0] dv [0:NE-1];  reg ev [0:NE-1];
    integer fd, r, i, a, b, c, ng, ne, nd;
    integer kg = 0, ke = 0, err_g = 0, err_e = 0, n_edge = 0;

    always #10 clk = ~clk;

    stage1_edge_pipeline uut (.clk(clk), .reset(reset), .in_valid(in_valid), .in_pixel(in_pixel),
                              .edge_threshold(edge_threshold),
                              .edge_valid(edge_valid), .edge_pixel(edge_pixel), .edge_x(edge_x), .edge_y(edge_y));

    initial begin
        $readmemh("Test.hex", image_mem);
        // Doc golden
        fd = $fopen("golden_model/vectors/test_gauss.txt", "r"); ng = 0;
        if (fd == 0) begin $display("FAIL: khong mo duoc test_gauss.txt"); $finish; end
        while (!$feof(fd) && ng < NG) begin r = $fscanf(fd, "%d %d %d\n", a, b, c); if (r == 3) begin gx[ng] = a; gy[ng] = b; gv[ng] = c; ng = ng + 1; end end
        $fclose(fd);
        fd = $fopen("golden_model/vectors/test_grad.txt", "r"); nd = 0;
        if (fd == 0) begin $display("FAIL: khong mo duoc test_grad.txt"); $finish; end
        while (!$feof(fd) && nd < NE) begin r = $fscanf(fd, "%d %d %d\n", a, b, c); if (r == 3) begin dv[nd] = c; nd = nd + 1; end end
        $fclose(fd);
        fd = $fopen("golden_model/vectors/test_edge.txt", "r"); ne = 0;
        if (fd == 0) begin $display("FAIL: khong mo duoc test_edge.txt"); $finish; end
        while (!$feof(fd) && ne < NE) begin r = $fscanf(fd, "%d %d %d\n", a, b, c); if (r == 3) begin ex[ne] = a; ey[ne] = b; ev[ne] = c; ne = ne + 1; end end
        $fclose(fd);

        clk = 0; reset = 0; in_valid = 0; in_pixel = 0; edge_threshold = T;
        #10 reset = 1; #10 reset = 0;
        for (i = 0; i < N; i = i + 1) begin
            @(negedge clk);
            in_pixel = image_mem[i];
            in_valid = 1;
            // Khoang trong valid de kiem tra pipeline (giua hang va cuoi hang)
            if (i == 40 * W + 77 || i == 90 * W + W - 1) begin
                in_valid = 0; @(negedge clk); @(negedge clk); in_valid = 1;
            end
        end
        @(negedge clk); in_valid = 0;
        repeat (20) @(negedge clk);

        if (ng != NG || nd != NE || ne != NE) begin err_e = err_e + 1; $display("FAIL: file golden thieu dong (%0d %0d %0d)", ng, nd, ne); end
        if (kg != NG) begin err_g = err_g + 1; $display("FAIL: %0d pixel Gaussian, ky vong %0d", kg, NG); end
        if (ke != NE) begin err_e = err_e + 1; $display("FAIL: %0d edge_valid, ky vong %0d", ke, NE); end
        if (err_g == 0 && err_e == 0)
            $display("PASS: TestEdgePipeline, %0d pixel Gaussian + %0d edge (%0d edge = 1, T=%0d), 0 loi", kg, ke, n_edge, T);
        else
            $display("FAIL: TestEdgePipeline, loi Gaussian = %0d, loi edge = %0d", err_g, err_e);
        $finish;
    end

    // Kiem tra luong Gaussian noi bo
    always @(posedge clk) begin
        #1;
        if (uut.g_valid) begin
            if (kg >= NG || uut.g_x !== gx[kg] || uut.g_y !== gy[kg] || uut.g_pixel !== gv[kg]) begin
                err_g = err_g + 1;
                if (err_g <= 5 && kg < NG)
                    $display("FAIL Gaussian #%0d: (%0d,%0d)=%0d, ky vong (%0d,%0d)=%0d", kg, uut.g_x, uut.g_y, uut.g_pixel, gx[kg], gy[kg], gv[kg]);
            end
            kg = kg + 1;
        end
    end

    // Kiem tra luong edge dau ra
    always @(posedge clk) begin
        #1;
        if (edge_valid) begin
            if (ke >= NE || edge_x !== ex[ke] || edge_y !== ey[ke] || uut.grad_mag !== dv[ke] || edge_pixel !== ev[ke]) begin
                err_e = err_e + 1;
                if (err_e <= 5 && ke < NE)
                    $display("FAIL edge #%0d: (%0d,%0d) d=%0d e=%b, ky vong (%0d,%0d) d=%0d e=%b", ke, edge_x, edge_y,
                             uut.grad_mag, edge_pixel, ex[ke], ey[ke], dv[ke], ev[ke]);
            end
            n_edge = n_edge + edge_pixel;
            ke = ke + 1;
        end
    end

endmodule
