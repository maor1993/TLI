module block_b #(
    parameter ADDR_WIDTH = 8,
    parameter DATA_WIDTH = 32
) (
    output [DATA_WIDTH-1:0]  top1_apb_prdata,
    output                   top1_apb_pready,
    output                   top1_apb_pslverr,
    input  [ADDR_WIDTH-1:0]  top1_apb_paddr,
    input  [3:0]             top1_apb_pstrb,
    input                    top1_apb_pwrite,
    input                    top1_apb_psel,
    input                    top1_apb_penable,
    input  [DATA_WIDTH-1:0]  top1_apb_pwdata,


    output [ADDR_WIDTH-1:0] o_top2_vgb_addr, // addr signal from SPI
    output [ADDR_WIDTH-1:0] o_top2_vgb_rdaddr, // raddr signal from SPI
    output                  o_top2_vgb_start, // start signal from SPI
    output                  o_top2_vgb_rw, // 0: write; 1: read from SPI
    output [DATA_WIDTH-1:0] o_top2_vgb_wdata, // wdata signal from SPI
    input                   i_top2_vgb_end, // end to SPI
    input                   i_top2_vgb_err, // err to SPI
    input [DATA_WIDTH-1:0]  i_top2_vgb_rdata, // read data to SPI


    input clk,
    input rstn

);

endmodule
