/*`timescale 1ns / 1ps

module tb_MMIO();

    // 1. Tín hiệu Clock và Reset

    reg clk;

    reg reset;

    // 2. Giao diện CPU Bus -> MMIO RegFile

    reg [31:0] addr;          

    reg [31:0] write_data;    

    reg MemWrite;             

    reg MemRead;              

    wire [31:0] read_data;    
    wire [31:0] src_addr;
    wire [31:0] dst_addr;



    // 3. Giao diện MMIO -> Hardware Accelerator

    wire start_pulse;

    wire [1:0] kernel_select;

    wire [31:0] src_addr;

    wire [31:0] dst_addr;

    wire [7:0] k0, k1, k2, k3, k4, k5, k6, k7, k8;



    // 4. Tín hiệu phản hồi từ Hardware Accelerator

    reg acc_busy;

    reg acc_done;

    

    initial begin

    clk = 0; reset = 0;

    #10 reset = 1;

    #10 reset = 0;


    #5 MemWrite = 1; addr = 8'h00; 

    #10 MemWrite = 0; addr = 8'h00; 
      
    #5 acc_busy = 1; acc_done = 0; 

    #20 acc_busy = 0; acc_done = 1;
    
    #5 acc_done = 0;
    
    wait (src_addr == 32'h00001000);
    wait (dst_addr == 32'h00002000);

    

    

    

    end

    

    

    always forever #10 clk = ~clk;

    

    

        MMIO_RegFile uut (

        .clk(clk),

        .reset(reset),

        .addr(addr),

        .write_data(write_data),

        .MemWrite(MemWrite),

        .MemRead(MemRead),

        .read_data(read_data),

        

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

endmodule*/

`timescale 1ns / 1ps

module tb_MMIO();

    // 1. Tín hiệu Clock và Reset
    reg clk;
    reg reset;

    // 2. Giao diện CPU Bus -> MMIO RegFile
    reg [31:0] addr;          
    reg [31:0] write_data;    
    reg MemWrite;             
    reg MemRead;              
    wire [31:0] read_data;    

    // 3. Giao diện MMIO -> Hardware Accelerator (Khai báo duy nhất 1 lần)
    wire start_pulse;
    wire [1:0] kernel_select;
    wire [31:0] src_addr;     // Đường dây quan sát địa chỉ nguồn
    wire [31:0] dst_addr;     // Đường dây quan sát địa chỉ đích
    wire [3:0] k0, k1, k2, k3, k4, k5, k6, k7, k8;

    // 4. Tín hiệu phản hồi từ Hardware Accelerator
    reg acc_busy;
    reg acc_done;

    // Chu kỳ Clock 20ns (50MHz)
    always #10 clk = ~clk;

    initial begin
        // Khởi tạo trạng thái ban đầu
        clk = 0; 
        reset = 0;
        addr = 32'h0;
        write_data = 32'h0;
        MemWrite = 0;
        MemRead = 0;
        acc_busy = 0;
        acc_done = 0;

        #10 reset = 1;
        #10 reset = 0;

        // --- BƯỚC A: GHI SRC_ADDR (Offset 0x08) = 0x00001000 ---
        @(posedge clk);
        addr = 32'h80000008; 
        write_data = 32'h00001000; 
        MemWrite = 1;
        
        // --- BƯỚC B: GHI DST_ADDR (Offset 0x0C) = 0x00002000 ---
        @(posedge clk);
        addr = 32'h8000000C; 
        write_data = 32'h00002000; 
        MemWrite = 1;

        // --- BƯỚC C: GIỮ NGUYÊN PHẦN KÍCH START VÀ GIẢ LẬP ACCELERATOR CỦA BẠN ---
        @(posedge clk);
        MemWrite = 1; 
        addr = 32'h80000000; 
        write_data = 32'h00000001; // Kích xung START (Offset 0x00)
        
        @(posedge clk);
        MemWrite = 0; 
        acc_busy = 1; 
        acc_done = 0; 

        #20;
        acc_busy = 0; 
        acc_done = 1;
        
        #5;
        acc_done = 0;

        // Kiểm tra tự động
        wait (src_addr == 32'h00001000);
        $display("[CHECK 1 PASSED] src_addr nhan dung gia tri: 0x%h", src_addr);

        wait (dst_addr == 32'h00002000);
        $display("[CHECK 2 PASSED] dst_addr nhan dung gia tri: 0x%h", dst_addr);

        #50;
        $finish;
    end

    // Instantiation Module MMIO_RegFile
    MMIO_RegFile uut (
        .clk(clk),
        .reset(reset),
        .addr(addr),
        .write_data(write_data),
        .MemWrite(MemWrite),
        .MemRead(MemRead),
        .read_data(read_data),
        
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

endmodule