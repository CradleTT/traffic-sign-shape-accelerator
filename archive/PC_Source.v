module PC_Source ( input branch, zero, Jump, JALR,
                   output reg [1:0] PCSource_out);
always @(*) begin
    if (Jump && JALR)
        PCSource_out = 2'b10;        // JAL
    else if (Jump)
        PCSource_out = 2'b01;        // JALR
    else if (branch && zero)
        PCSource_out = 2'b01;        // BEQ taken
    else
        PCSource_out = 2'b00;        // PC + 4
end
endmodule
