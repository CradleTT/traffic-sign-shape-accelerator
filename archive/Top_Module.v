`timescale 1ns / 1ps

module Risc_V (
    input clk,
    input reset,

    // Giao diện kết nối ngoại vi ra Hardware Accelerator
    output start_pulse,
    output [1:0] kernel_select,
    output [31:0] src_addr,
    output [31:0] dst_addr,
    output [7:0] k0, k1, k2, k3, k4, k5, k6, k7, k8,

    input acc_busy,
    input acc_done
);

    // =========================================================================
    // KHAI BÁO CÁC ĐƯỜNG DÂY NỘI BỘ (INTERNAL WIRES)
    // =========================================================================
    wire [31:0] PcOut, nextPCOut, sumOut, PcTarget, InstructionsOut;
    wire [31:0] readdata1, readdata2, ImmExtOut, Mux1Out, ALUresultOut;
    wire [31:0] DataMemoryOut, mmio_read_data, Result;
    wire [3:0]  ALUControlOut;
    wire [1:0]  ALUOpOut, PCSourceOut;
    wire        BranchOut, MemReadOut, MemtoRegOut, MemWriteOut, ALUSrcOut, RegWriteOut, JumpOut, JALROut, Zer0;

    // Giải mã địa chỉ MMIO: Bit 31 của ALUResult = 1 (Địa chỉ 0x8000_0000)
    wire is_mmio = ALUresultOut[31];

    // =========================================================================
    // 1. INSTRUCTION FETCH & PROGRAM COUNTER
    // =========================================================================
    Program_Counter Program_Counter (
        .clk(clk),
        .reset(reset),
        .PC_in(PcTarget),
        .PC_out(PcOut)
    );

    PcPlus4 PcPlus4 (
        .fromPC(PcOut),
        .nextPC(nextPCOut)
    );

    InstructionMemory InstructionMemory (
        .read_address(PcOut),
        .instruction_out(InstructionsOut)
    );

    // =========================================================================
    // 2. INSTRUCTION DECODE & REGISTER FILE
    // =========================================================================
    Control_Unit Control_Unit (
        .instruction(InstructionsOut[6:0]), // Tên port trong code của bạn là 'instruction'
        .Branch(BranchOut),
        .MemRead(MemReadOut),
        .MemtoReg(MemtoRegOut),
        .MemWrite(MemWriteOut),
        .ALUSrc(ALUSrcOut),
        .RegWrite(RegWriteOut),
        .Jump(JumpOut),
        .JALR(JALROut),
        .ALUOp(ALUOpOut)
    );

    ALU_Control ALU_Control (
        .fun7(InstructionsOut[31:25]),      // Tên port trong code của bạn là 'fun7'
        .fun3(InstructionsOut[14:12]),      // Tên port trong code của bạn là 'fun3'
        .ALUop(ALUOpOut),                    // Tên port trong code của bạn là 'ALUop'
        .Control_out(ALUControlOut)
    );

    ImmGen ImmGen (
        .Opcode(InstructionsOut[6:0]),
        .instruction(InstructionsOut),
        .ImmExt(ImmExtOut)
    );

    Register_File Register_File (
        .clk(clk),
        .WriteReg(RegWriteOut),             // Tên port trong code của bạn là 'WriteReg'
        .Rs1(InstructionsOut[19:15]),       // Tên port trong code của bạn là 'Rs1'
        .Rs2(InstructionsOut[24:20]),       // Tên port trong code của bạn là 'Rs2'
        .Rd(InstructionsOut[11:7]),         // Tên port trong code của bạn là 'Rd'
        .Write_data(Result),
        .read_data1(readdata1),
        .read_data2(readdata2)
    );

    Mux1 Mux1 (
        .sellect(ALUSrcOut),                // Tên port trong code của bạn là 'sellect'
        .I11(readdata2),
        .I12(ImmExtOut),
        .Y1(Mux1Out)                        // Tên port trong code của bạn là 'Y1'
    );

    // =========================================================================
    // 3. EXECUTE & ALU (NƠI XUẤT ĐỊA CHỈ TRÊN BUS)
    // =========================================================================
    ALU_unit ALU_unit (
        .A(readdata1),
        .B(Mux1Out),
        .Control_in(ALUControlOut),
        .zero(Zer0),
        .ALU_result(ALUresultOut)           // <-- ĐỊA CHỈ NẰM TẠI ĐÂY!
    );

    Adder Adder (
        .in1(PcOut),
        .in2(ImmExtOut),
        .sum(sumOut)
    );

    PC_Source PC_Source (
        .branch(BranchOut),
        .zero(Zer0),
        .Jump(JumpOut),
        .JALR(JALROut),
        .PCSource_out(PCSourceOut)
    );

    Mux2 Mux2 (
        .sellect(PCSourceOut),
        .I21(nextPCOut),
        .I22(sumOut),
        .I23(ALUresultOut),
        .Y2(PcTarget)
    );

    // =========================================================================
    // 4. DATA MEMORY (Chỉ bật MemWrite/MemRead khi is_mmio = 0)
    // =========================================================================
    Data_memory Data_memory (
        .clk(clk),
        .reset(reset),
        .MemWrite(MemWriteOut & ~is_mmio),
        .MemRead(MemReadOut & ~is_mmio),
        .read_address(ALUresultOut),
        .Write_data(readdata2),
        .MemoryData_out(DataMemoryOut)
    );

    // =========================================================================
    // 5. MMIO REGISTER FILE (Chỉ bật MemWrite/MemRead khi is_mmio = 1)
    // =========================================================================
    MMIO_RegFile MMIO_RegFile (
        .clk(clk),
        .reset(reset),
        .addr(ALUresultOut),
        .write_data(readdata2),
        .MemWrite(MemWriteOut & is_mmio),
        .MemRead(MemReadOut & is_mmio),
        .read_data(mmio_read_data),
        
        .start_pulse(start_pulse),
        .kernel_select(kernel_select),
        .src_addr(src_addr),
        .dst_addr(dst_addr),
        .k0(k0), .k1(k1), .k2(k2),
        .k3(k3), .k4(k4), .k5(k5),
        .k6(k6), .k7(k7), .k8(k8),
        .acc_busy(acc_busy),
        .acc_done(acc_done)
    );

    // =========================================================================
    // 6. MUX CHỌN DỮ LIỆU ĐỌC VỀ REGISTER FILE (RAM VS MMIO)
    // =========================================================================
    wire [31:0] FinalMemDataRead = is_mmio ? mmio_read_data : DataMemoryOut;

    Mux3 Mux3 (
        .sellect(MemtoRegOut),
        .I31(ALUresultOut),
        .I32(FinalMemDataRead),
        .Y3(Result)
    );

endmodule