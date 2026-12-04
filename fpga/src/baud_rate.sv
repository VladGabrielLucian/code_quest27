module baud_rate #(
    parameter WIDTH = 16
) (
    input  logic             clk,
    input  logic             rst_n,
    input  logic [WIDTH-1:0] divizor, // CLK_FREQ / (16 * BAUD); @100MHz: 651 pt 9600, 54 pt 115200
    output logic             tick_baud
);
    logic [WIDTH-1:0] counter;

    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            counter   <= '0;
            tick_baud <= 1'b0;
        end else if (divizor <= 16'd1 || counter >= divizor - 1'b1) begin
            counter   <= '0;
            tick_baud <= 1'b1;
        end else begin
            counter   <= counter + 1'b1;
            tick_baud <= 1'b0;
        end
    end
endmodule
