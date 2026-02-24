module SC8T_AN2X1P5_CSC24L (Z,A,B);
	input A,B;
	output [3:0] Z;

	buf(B_buf,B);
	buf(A_buf,A);


	//instantiations of standard logic
	and (Z[0],A_buf,B_buf);
	//// Specify block section 
	
endmodule
