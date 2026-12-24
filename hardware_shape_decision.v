`timescale 1ns / 1ps

// HARDWARE SHAPE DECISION (Stage 2): chay sau frame_end, doc mang cua integral projection unit
// va multiplierless extent unit, xuat shape_class[2:0].
//
//  1. Loc nen bang hinh chieu: y0/y1 = dong dau/cuoi co P_H >= max(P_H) >> TRIM_SHIFT (toi thieu 1),
//     x0/x1 tuong tu voi P_V. Quet tu hai dau, dong va cot song song.
//  2. W = x1-x0+1, H = y1-y0+1. W hoac H < MIN_SIZE -> 000 none; W > 2H hoac H > 2W -> 111 uncertain.
//  3. Do rong dong (kep trong [x0, x1], max trong +-2 dong) tai y0 + H/16, H/8, H/4, H/2 -> r1, r2, r4, r8.
//  4. Cay quyet dinh (so sanh r/W voi q/16 bang (r << 4) < q*W, q*W tinh bang shift-add):
//       r8 < Q_MID/16  -> 001 tam giac
//       r1 >= Q_TOP/16 -> 011 vuong / chu nhat
//       r2 < Q_DIA/16  -> 100 thoi
//       r4 < Q_OCT/16  -> 101 bat giac
//       con lai        -> 010 tron
// Nguong mac dinh lay tu thuc nghiem golden model (golden_model/stage2_golden.py, DECISION_PARAMS).
// Thoi gian: <= (Y_LAST - Y_FIRST + 1) nhip moi lan quet x 2 + 21 nhip lay mau + vai nhip (< 300 nhip).
module hardware_shape_decision #(
    parameter IMG_WIDTH  = 128,
    parameter IMG_HEIGHT = 128,
    parameter X_WIDTH    = $clog2(IMG_WIDTH),
    parameter Y_WIDTH    = $clog2(IMG_HEIGHT),
    parameter CNT_WIDTH  = 8,
    parameter X_FIRST    = 2,
    parameter X_LAST     = IMG_WIDTH - 3,
    parameter Y_FIRST    = 2,
    parameter Y_LAST     = IMG_HEIGHT - 3,
    parameter TRIM_SHIFT = 3,
    parameter MIN_SIZE   = 16,
    parameter Q_MID      = 13,
    parameter Q_TOP      = 11,
    parameter Q_DIA      = 7,
    parameter Q_OCT      = 14
)(
    input                       clk,
    input                       reset,
    input                       start,          // frame_end
    // Integral projection unit
    input      [CNT_WIDTH-1:0]  max_ph,
    input      [CNT_WIDTH-1:0]  max_pv,
    input      [CNT_WIDTH-1:0]  ph_out,
    input      [CNT_WIDTH-1:0]  pv_out,
    output reg [X_WIDTH-1:0]    rd_col,
    // Doc chung dong cho P_H va RL/RR/HAS
    output reg [Y_WIDTH-1:0]    rd_row,
    // Multiplierless extent unit
    input      [X_WIDTH-1:0]    rl_out,
    input      [X_WIDTH-1:0]    rr_out,
    input                       has_out,
    // Ket qua
    output reg [2:0]            shape_class,
    output reg                  class_valid,    // Xung 1 nhip khi co ket qua
    output reg                  decision_done   // Giu 1 sau khi co ket qua
);

    localparam CLS_NONE = 3'b000, CLS_TRI = 3'b001, CLS_CIR = 3'b010, CLS_SQ = 3'b011,
               CLS_DIA  = 3'b100, CLS_OCT = 3'b101, CLS_UNC = 3'b111;

    localparam S_IDLE = 3'd0, S_LO = 3'd1, S_HI = 3'd2, S_CHECK = 3'd3,
               S_SAMPLE = 3'd4, S_DECIDE = 3'd5, S_DONE = 3'd6;

    localparam DW = X_WIDTH + 1;          // Do rong cho W, H, r
    localparam MW = DW + 5;               // Do rong cho (r << 4) va q*W

    // Nhan hang so bang shift-add (q la tham so -> chi con cac bo cong co dinh)
    function [MW-1:0] mul_q;
        input [4:0]    q;
        input [DW-1:0] v;
        integer b;
        begin
            mul_q = 0;
            for (b = 0; b < 5; b = b + 1)
                if (q[b]) mul_q = mul_q + ({{(MW-DW){1'b0}}, v} << b);
        end
    endfunction

    reg [2:0]           state;
    reg [CNT_WIDTH-1:0] thr_h, thr_v;
    reg                 fy, fx;            // Da tim thay bien dong / cot trong lan quet hien tai
    reg [Y_WIDTH-1:0]   y0, y1;
    reg [X_WIDTH-1:0]   x0, x1;
    reg [1:0]           kidx;              // 0..3 -> H>>4, H>>3, H>>2, H>>1
    reg [2:0]           j;                 // 0..4 -> dong yc-2 .. yc+2
    reg [DW-1:0]        best;
    reg [DW-1:0]        r1, r2, r4, r8;
    // Thanh ghi pipeline cat path: dia chi dong lay mau | doc LUTRAM + do rong + max
    reg [Y_WIDTH-1:0]   y_smp_r;
    reg                 smp_v;             // y_smp_r hop le
    reg [1:0]           kidx_r;
    reg [2:0]           j_r;

    wire [DW-1:0] w = x1 - x0 + 1'b1;
    wire [DW-1:0] h = y1 - y0 + 1'b1;

    // Nguong loc nen: max >> TRIM_SHIFT, toi thieu 1
    wire [CNT_WIDTH-1:0] th_h_raw = max_ph >> TRIM_SHIFT;
    wire [CNT_WIDTH-1:0] th_v_raw = max_pv >> TRIM_SHIFT;

    // Dong lay mau: y = clamp(yc + j - 2, y0, y1), yc = y0 + (H >> (4 - kidx))
    wire [DW-1:0] h_sh  = h >> (3'd4 - kidx);
    wire [DW:0]   y_raw = y0 + h_sh + j;                   // = (yc + j - 2) + 2, khong am
    wire [DW:0]   y_lo  = y0 + 2'd2;
    wire [DW:0]   y_hi  = y1 + 2'd2;
    wire [Y_WIDTH-1:0] y_smp = (y_raw < y_lo) ? y0 : (y_raw > y_hi) ? y1 : (y_raw - 2'd2);

    // Do rong dong kep trong [x0, x1]
    wire [X_WIDTH-1:0] cl = (rl_out > x0) ? rl_out : x0;
    wire [X_WIDTH-1:0] cr = (rr_out < x1) ? rr_out : x1;
    wire [DW-1:0]      width = (has_out && cr >= cl) ? (cr - cl + 1'b1) : {DW{1'b0}};
    wire [DW-1:0]      best_n = (width > best) ? width : best;

    // Dia chi doc
    always @(*) begin
        rd_row = (state == S_SAMPLE) ? y_smp_r : (state == S_HI) ? y1 : y0;
        rd_col = (state == S_HI) ? x1 : x0;
    end

    always @(posedge clk or posedge reset) begin
        if (reset) begin
            state <= S_IDLE; shape_class <= CLS_NONE; class_valid <= 1'b0; decision_done <= 1'b0;
            thr_h <= 0; thr_v <= 0; fy <= 1'b0; fx <= 1'b0;
            y0 <= 0; y1 <= 0; x0 <= 0; x1 <= 0; kidx <= 0; j <= 0; best <= 0;
            r1 <= 0; r2 <= 0; r4 <= 0; r8 <= 0;
            y_smp_r <= 0; smp_v <= 1'b0; kidx_r <= 0; j_r <= 0;
        end else begin
            class_valid <= 1'b0;
            case (state)
                S_IDLE: if (start) begin
                    if (max_ph == 0) begin
                        shape_class <= CLS_NONE; state <= S_DONE; class_valid <= 1'b1; decision_done <= 1'b1;
                    end else begin
                        thr_h <= (th_h_raw == 0) ? 1 : th_h_raw;
                        thr_v <= (th_v_raw == 0) ? 1 : th_v_raw;
                        y0 <= Y_FIRST; x0 <= X_FIRST; fy <= 1'b0; fx <= 1'b0;
                        state <= S_LO;
                    end
                end
                // Quet tu dau: y0, x0 dung tai dong/cot dau tien vuot nguong
                S_LO: begin
                    if (!fy) begin if (ph_out >= thr_h) fy <= 1'b1; else y0 <= y0 + 1'b1; end
                    if (!fx) begin if (pv_out >= thr_v) fx <= 1'b1; else x0 <= x0 + 1'b1; end
                    if ((fy || ph_out >= thr_h) && (fx || pv_out >= thr_v)) begin
                        y1 <= Y_LAST; x1 <= X_LAST; fy <= 1'b0; fx <= 1'b0; state <= S_HI;
                    end
                end
                // Quet tu cuoi: y1, x1 dung tai dong/cot cuoi cung vuot nguong
                S_HI: begin
                    if (!fy) begin if (ph_out >= thr_h) fy <= 1'b1; else y1 <= y1 - 1'b1; end
                    if (!fx) begin if (pv_out >= thr_v) fx <= 1'b1; else x1 <= x1 - 1'b1; end
                    if ((fy || ph_out >= thr_h) && (fx || pv_out >= thr_v)) state <= S_CHECK;
                end
                S_CHECK: begin
                    if (w < MIN_SIZE || h < MIN_SIZE) begin
                        shape_class <= CLS_NONE; state <= S_DONE; class_valid <= 1'b1; decision_done <= 1'b1;
                    end else if (w > (h << 1) || h > (w << 1)) begin
                        shape_class <= CLS_UNC; state <= S_DONE; class_valid <= 1'b1; decision_done <= 1'b1;
                    end else begin
                        kidx <= 0; j <= 0; best <= 0; smp_v <= 1'b0; state <= S_SAMPLE;
                    end
                end
                S_SAMPLE: begin
                    // Tang 1: tinh dia chi dong va chot vao y_smp_r
                    y_smp_r <= y_smp; kidx_r <= kidx; j_r <= j; smp_v <= 1'b1;
                    if (j == 3'd4) begin j <= 0; kidx <= kidx + 1'b1; end
                    else j <= j + 1'b1;
                    // Tang 2: doc RL/RR/HAS tai y_smp_r, tinh do rong va max
                    if (smp_v) begin
                        if (j_r == 3'd4) begin
                            case (kidx_r)
                                2'd0: r1 <= best_n;
                                2'd1: r2 <= best_n;
                                2'd2: r4 <= best_n;
                                2'd3: r8 <= best_n;
                            endcase
                            best <= 0;
                            if (kidx_r == 2'd3) state <= S_DECIDE;
                        end else begin
                            best <= best_n;
                        end
                    end
                end
                S_DECIDE: begin
                    if ({r8, 4'b0000} < mul_q(Q_MID, w))       shape_class <= CLS_TRI;
                    else if ({r1, 4'b0000} >= mul_q(Q_TOP, w)) shape_class <= CLS_SQ;
                    else if ({r2, 4'b0000} < mul_q(Q_DIA, w))  shape_class <= CLS_DIA;
                    else if ({r4, 4'b0000} < mul_q(Q_OCT, w))  shape_class <= CLS_OCT;
                    else                                       shape_class <= CLS_CIR;
                    class_valid <= 1'b1; decision_done <= 1'b1; state <= S_DONE;
                end
                S_DONE: ;   // Giu ket qua den khi reset
                default: state <= S_IDLE;
            endcase
        end
    end

endmodule
