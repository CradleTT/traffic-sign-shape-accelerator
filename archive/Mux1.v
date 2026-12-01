module Mux1 ( input sellect,                        //For Imm
              input [31:0] I11, I12,
              output [31:0] Y1);
         assign Y1 = (sellect == 0) ? I11 : I12;             
endmodule
