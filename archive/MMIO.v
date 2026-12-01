`timescale 1ns / 1ps

module MMIO_RegFile (
    input clk,
    input reset,
    
    // CPU Bus Interface
    input [31:0] addr,          // Tín hiệu ALUresultOut từ CPU
    input [31:0] write_data,    // Tín hiệu Write_data từ CPU (rs2)
    input MemWrite,             // Tín hiệu ghi từ Control Unit
    input MemRead,              // Tín hiệu đọc từ Control Unit
    output reg [31:0] read_data,// Dữ liệu đọc trả về CPU
    
    // Hardware Accelerator Interface
    output reg start_pulse,     // Xung kích hoạt Accelerator (rộng đúng 1 clock)
    output [1:0] kernel_select, // 00: Gaussian, 01: Sobel, 10: Sharpen
    output [31:0] src_addr,     // Địa chỉ RAM chứa ảnh gốc
    output [31:0] dst_addr,     // Địa chỉ RAM ghi kết quả
    output reg [7:0] k0, k1, k2,
                     k3, k4, k5,
                     k6, k7, k8,
                     
    input acc_busy,             // Accelerator báo bận
    input acc_done              // Accelerator báo hoàn thành
);

    // Mảng thanh ghi nội bộ (MMIO Map)
    reg [31:0] CTRL_REG;        // Offset 0x00: [0]=START, [2:1]=KERNEL_SEL
    reg [31:0] SRC_ADDR_REG;    // Offset 0x08
    reg [31:0] DST_ADDR_REG;    // Offset 0x0C
    reg done_flag;              // Cờ DONE trong STAT_REG (Offset 0x04)

    wire [7:0] offset = addr[7:0]; // 8-bit offset địa chỉ thấp

    // -------------------------------------------------------------------------
    // 1. GHI DỮ LIỆU TỪ CPU TỚI CÁC THANH GHI (Lệnh Store - sw)
    // -------------------------------------------------------------------------
    always @(posedge clk or posedge reset) begin
        if (reset) begin
            CTRL_REG     <= 32'h0;
            SRC_ADDR_REG <= 32'h0;
            DST_ADDR_REG <= 32'h0;
            k0 <= 8'd0; k1 <= 8'd0; k2 <= 8'd0;
            k3 <= 8'd0; k4 <= 8'd0; k5 <= 8'd0;
            k6 <= 8'd0; k7 <= 8'd0; k8 <= 8'd0;
        end else begin
            // Xóa bit START sau khi đã xử lý để tránh phát xung liên tục
            if (CTRL_REG[0]) begin
                CTRL_REG[0] <= 1'b0;
            end

            if (MemWrite) begin
                case (offset)
                    8'h00: CTRL_REG     <= write_data;
                    8'h08: SRC_ADDR_REG <= write_data;
                    8'h0C: DST_ADDR_REG <= write_data;
                    8'h10: {k3, k2, k1, k0} <= write_data;
                    8'h14: {k7, k6, k5, k4} <= write_data;
                    8'h18: k8              <= write_data[7:0];
                endcase
            end
        end
    end

    // -------------------------------------------------------------------------
    // 2. PHÁT XUNG START_PULSE CHUẨN (Bắt sườn ghi vào CTRL_REG[0])
    // -------------------------------------------------------------------------
    always @(posedge clk or posedge reset) begin
        if (reset) begin
            start_pulse <= 1'b0;
        end else begin
            // Phát xung start_pulse = 1 khi CPU ghi byte 0x00 có bit 0 = 1
            if (MemWrite && (offset == 8'h00)) begin
                start_pulse <= 1'b1;
            end else begin
                start_pulse <= 1'b0;
            end
        end
    end

    // -------------------------------------------------------------------------
    // 3. QUẢN LÝ CỜ STAT_REG & HÀNH VI CLEAR-ON-READ
    // -------------------------------------------------------------------------
    always @(posedge clk or posedge reset) begin
        if (reset) begin
            done_flag <= 1'b0;
        end else begin
            if (acc_done) begin
                done_flag <= 1'b1;
            end else if (MemRead && (offset == 8'h04)) begin
                done_flag <= 1'b0; // Tự động xóa cờ khi CPU đọc STAT_REG (lw)
            end
        end
    end

    // -------------------------------------------------------------------------
    // 4. ĐỌC DỮ LIỆU TRẢ VỀ CPU (Lệnh Load - lw)
    // -------------------------------------------------------------------------
    always @(*) begin
        if (MemRead) begin
            case (offset)
                8'h00: read_data = CTRL_REG;
                8'h04: read_data = {30'b0, done_flag, acc_busy}; // STAT_REG: bit1=DONE, bit0=BUSY
                8'h08: read_data = SRC_ADDR_REG;
                8'h0C: read_data = DST_ADDR_REG;
                default: read_data = 32'h0;
            endcase
        end else begin
            read_data = 32'h0;
        end
    end

    // Ghép nối tín hiệu ra Accelerator
    assign kernel_select = CTRL_REG[2:1];
    assign src_addr      = SRC_ADDR_REG;
    assign dst_addr      = DST_ADDR_REG;

endmodule