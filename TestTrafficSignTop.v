`timescale 1ns / 1ps

// Testbench tu kiem tra cho traffic_sign_top (toan he thong, Stage 1 + Stage 2)
// Lap qua bo anh co nhan: dataset/tb_expected.txt (sinh boi golden_model/gen_dataset_expected.py)
//   moi dong: name label golden_class x0 x1 y0 y1 r1 r2 r4 r8
// Voi moi anh: nap dataset/hex/<name>.hex vao Image BRAM, reset, chay den class_valid.
//   - Kiem tra bit-exact voi golden model: shape_class, bien da loc nen (x0..y1), do rong r1..r8.
//   - Tinh Classification Accuracy (%) so voi nhan that.
// Chon 1 anh de kiem tra ky (xem song): +IMG=<ten> (vd +IMG=cir_03), hoac sua IMG_DEFAULT ben duoi.
//   Vivado GUI: xsim.simulate.xsim.more_options = -testplusarg IMG=cir_03
//   Khong co +IMG va IMG_DEFAULT = "": chay ca bo anh nhu cu.
module TestTrafficSignTop();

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

    reg [8*256-1:0] fpath;   // XSim 2024.2 crash khi $fopen(tb_path(...)) long nhau: gan duong dan vao reg truoc

    localparam MAXIMG = 64;
    localparam T = 3;    // Edge threshold da duyet
    localparam [8*16-1:0] IMG_DEFAULT = "";   // Ten anh mac dinh khi khong co +IMG ("" = ca bo anh)

    reg clk, reset;
    reg [4:0] edge_threshold;
    wire [2:0] shape_class;
    wire class_valid, decision_done, acc_busy;

    traffic_sign_top #(.INIT_FILE("Test.hex")) uut (
        .clk(clk), .reset(reset), .edge_threshold(edge_threshold),
        .shape_class(shape_class), .class_valid(class_valid), .decision_done(decision_done), .acc_busy(acc_busy));

    always #10 clk = ~clk;

    reg [8*16-1:0] name;
    reg [8*128-1:0] fname;
    integer fd, r, n, i, lab, gc, ex0, ex1, ey0, ey1, er1, er2, er4, er8;
    integer correct = 0, mismatch = 0, cyc, cyc_total = 0;
    reg ok_feat;
    reg [8*16-1:0] img_sel;   // Ten anh duoc chon (rong = chay ca bo anh)
    reg one_img;

    initial begin
        clk = 0; reset = 1; edge_threshold = T;
        img_sel = 0;
        if (!$value$plusargs("IMG=%s", img_sel)) img_sel = IMG_DEFAULT;
        one_img = (img_sel != 0);
        if (one_img) $display("Chi chay 1 anh: %0s", img_sel);
        fpath = tb_path("dataset/tb_expected.txt"); fd = $fopen(fpath, "r");
        if (fd == 0) begin $display("FAIL: khong mo duoc dataset/tb_expected.txt (chay gen_dataset_expected.py)"); $finish; end
        n = 0;
        while (!$feof(fd) && n < MAXIMG) begin
            r = $fscanf(fd, "%s %d %d %d %d %d %d %d %d %d %d\n", name, lab, gc, ex0, ex1, ey0, ey1, er1, er2, er4, er8);
            if (r == 11 && (!one_img || name == img_sel)) begin
                n = n + 1;
                // Nap anh moi vao Image BRAM roi reset he thong
                $sformat(fname, "dataset/hex/%0s.hex", name);
                reset = 1;
                $readmemh(tb_path(fname), uut.s1.bram.mem);
                repeat (3) @(negedge clk);
                reset = 0;
                cyc = 0;
                while (class_valid !== 1'b1 && cyc < 40000) begin @(posedge clk); #1; cyc = cyc + 1; end
                cyc_total = cyc_total + cyc;

                ok_feat = 1;
                if (ex0 >= 0 && (uut.s2.hsd.x0 !== ex0 || uut.s2.hsd.x1 !== ex1 || uut.s2.hsd.y0 !== ey0 || uut.s2.hsd.y1 !== ey1)) ok_feat = 0;
                if (er1 >= 0 && (uut.s2.hsd.r1 !== er1 || uut.s2.hsd.r2 !== er2 || uut.s2.hsd.r4 !== er4 || uut.s2.hsd.r8 !== er8)) ok_feat = 0;
                if (cyc >= 40000 || shape_class !== gc || !ok_feat) begin
                    mismatch = mismatch + 1;
                    $display("FAIL %0s: RTL class=%b (x0=%0d x1=%0d y0=%0d y1=%0d r=%0d,%0d,%0d,%0d), golden class=%b (x0=%0d x1=%0d y0=%0d y1=%0d r=%0d,%0d,%0d,%0d)",
                             name, shape_class, uut.s2.hsd.x0, uut.s2.hsd.x1, uut.s2.hsd.y0, uut.s2.hsd.y1, uut.s2.hsd.r1, uut.s2.hsd.r2, uut.s2.hsd.r4, uut.s2.hsd.r8,
                             gc[2:0], ex0, ex1, ey0, ey1, er1, er2, er4, er8);
                end
                if (shape_class === lab) correct = correct + 1;
                $display("%-8s nhan=%b RTL=%b %s (%0d nhip)", name, lab[2:0], shape_class, (shape_class === lab) ? "dung" : "SAI", cyc);
            end
        end
        $fclose(fd);
        if (n == 0) begin $display("FAIL: khong tim thay anh %0s trong dataset/tb_expected.txt", img_sel); $finish; end

        $display("Classification Accuracy: %0d / %0d = %0d.%0d %%", correct, n, (correct * 100) / n, ((correct * 1000) / n) % 10);
        $display("Trung binh %0d nhip / anh (tu reset den class_valid)", cyc_total / n);
        if (mismatch == 0)
            $display("PASS: TestTrafficSignTop, %0d anh, RTL khop bit-exact voi golden model", n);
        else
            $display("FAIL: TestTrafficSignTop, %0d / %0d anh lech golden model", mismatch, n);
        $finish;
    end

endmodule
