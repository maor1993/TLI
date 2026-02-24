//----------------------------------------------------------------------------
// Date		: $Date: 2020/12/29 19:12:13 $
// Copyright	: 1997-2020 by Synopsys, Inc., All Rights Reserved.
// Revision	: $Revision: 1.1 $
//----------------------------------------------------------------------------

//----------------------------------------------------------------------------
// Cell model definitions.
//----------------------------------------------------------------------------


`timescale 1ps / 1ps

`ifndef SNPS_SEQ_DELAY
`define SNPS_SEQ_DELAY 10
`endif
`ifndef SNPS_COMBO_DELAY
`define SNPS_COMBO_DELAY 0 
`endif
`ifndef SNPS_CKGT_DELAY
`define SNPS_CKGT_DELAY 0
`endif
`ifndef SNPS_CKGTLT_DELAY
`define SNPS_CKGTLT_DELAY 0
`endif
`ifndef SNPS_LAT_DELAY
`define SNPS_LAT_DELAY 10
`endif

`ifdef VIRL_functiononly
    `delay_mode_distributed
    `define _fv
    `define SNPS_MASK_X_OUT_LATCH
    `ifndef SNPS_STD_PRIMS
      `define SNPS_MASK_ERR_UDP
    `endif
`else
    `delay_mode_path
`endif


//%BEGIN HDBLVT24_OR4B_D_8

`celldefine
module HDBLVT24_OR4B_D_8 (X, A, B1, B2, B3);
   output X;
   input A, B1, B2, B3;

   wire int_res_0;

   /////////////////////////////////////
   //          FUNCTIONALITY          //
   /////////////////////////////////////

   not inst0  (int_res_0, A);

   /////////////////////////////////////
   //             TIMING              //
   /////////////////////////////////////

   `ifdef VIRL_functiononly
       or #`SNPS_COMBO_DELAY  instt0 (X, int_res_0, B1, B2, B3);
   `else
       or instt0  (X, int_res_0, B1, B2, B3);
   `endif

   `ifdef VIRL_functiononly

   `else


specify
if (B1==1'b0 && B2==1'b0 && B3==1'b0) (A -=> X)=(0, 0);
if (A==1'b1 && B2==1'b0 && B3==1'b0) (B1 +=> X)=(0, 0);
if (A==1'b1 && B1==1'b0 && B3==1'b0) (B2 +=> X)=(0, 0);
if (A==1'b1 && B1==1'b0 && B2==1'b0) (B3 +=> X)=(0, 0);
endspecify
   `endif

endmodule
`endcelldefine

//%END HDBLVT24_OR4B_D_8

//%BEGIN HDBLVT24_OR4_1

`celldefine
module HDBLVT24_OR4_1 (X, A1, A2, A3, A4);
   output X;
   input A1, A2, A3, A4;

   /////////////////////////////////////
   //          FUNCTIONALITY          //
   /////////////////////////////////////


   /////////////////////////////////////
   //             TIMING              //
   /////////////////////////////////////
   `ifdef VIRL_functiononly
      or #`SNPS_COMBO_DELAY  instt0 (X, A1, A2, A3, A4);
   `else
      or instt0  (X, A1, A2, A3, A4);
   `endif

   `ifdef VIRL_functiononly

   `else


specify
if (A2==1'b0 && A3==1'b0 && A4==1'b0) (A1 +=> X)=(0, 0);
if (A1==1'b0 && A3==1'b0 && A4==1'b0) (A2 +=> X)=(0, 0);
if (A1==1'b0 && A2==1'b0 && A4==1'b0) (A3 +=> X)=(0, 0);
if (A1==1'b0 && A2==1'b0 && A3==1'b0) (A4 +=> X)=(0, 0);
endspecify
   `endif

endmodule
`endcelldefine

//%END HDBLVT24_OR4_1

//%BEGIN HDBLVT24_OR4_12

`celldefine
module HDBLVT24_OR4_12 (X, A1, A2, A3, A4);
   output X;
   input A1, A2, A3, A4;

   /////////////////////////////////////
   //          FUNCTIONALITY          //
   /////////////////////////////////////


   /////////////////////////////////////
   //             TIMING              //
   /////////////////////////////////////
   `ifdef VIRL_functiononly
      or #`SNPS_COMBO_DELAY  instt0 (X, A1, A2, A3, A4);
   `else
      or instt0  (X, A1, A2, A3, A4);
   `endif

   `ifdef VIRL_functiononly

   `else


specify
if (A2==1'b0 && A3==1'b0 && A4==1'b0) (A1 +=> X)=(0, 0);
if (A1==1'b0 && A3==1'b0 && A4==1'b0) (A2 +=> X)=(0, 0);
if (A1==1'b0 && A2==1'b0 && A4==1'b0) (A3 +=> X)=(0, 0);
if (A1==1'b0 && A2==1'b0 && A3==1'b0) (A4 +=> X)=(0, 0);
endspecify
   `endif

endmodule
`endcelldefine

//%END HDBLVT24_OR4_12
