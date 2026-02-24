`include "tests/testfiles/vlog/include_data001.vh"

module block_c (
    output [31:0]            top1_apb_prdata,
    output                   top1_apb_pready,
    output                   top1_apb_slverr,
    input  [9:0]             top1_apb_paddr,
    input  [3:0]             top1_apb_pstrb,
    input                    top1_apb_pwrite,
    input                    top1_apb_psel,
    input                    top1_apb_penable,
    input  [31:0]            top1_apb_pwdata,

`ifdef ADD_DDD
    input  [4:0]             i_ddd_en,
    input                    i_ddd_trig,
    output                   o_output1,
    output                   o_output2,
    output                   o_output3,
`endif
    
    input en,
    input clk,
    input rstn

);

endmodule