module Data_memory ( input clk, reset, MemWrite, MemRead,
                     input [31:0] read_address, Write_data,
                     output [31:0] MemoryData_out);
integer i;
reg [31:0] D_mem [31:0];
always @(posedge clk or posedge reset)
begin
if (reset)
            begin
                    for(i=0; i<32; i=i+1) begin
                    D_mem[i] <= 32'b00; end
            end
else if (MemWrite) begin
            D_mem[read_address] <= Write_data;
            end
end
assign MemoryData_out = (MemRead) ? D_mem[read_address] : 32'b00;
endmodule
