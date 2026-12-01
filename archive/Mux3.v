module Mux3 ( input sellect,                        //For Data memory
              input [31:0] I31, I32,
              output [31:0] Y3);     
         assign Y3 = (sellect == 0) ? I31 : I32;         
endmodule
