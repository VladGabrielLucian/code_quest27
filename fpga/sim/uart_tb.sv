`timescale 1ns / 1ps

module top_tb;

    logic        clk;
    logic        rst_n;
    logic [15:0] divizor;
    logic [7:0]  data_in;
    logic        write_en;
    logic        stop_bit;
    logic        parity_type;
    logic        parity_en;
    logic        read_en;

    logic [7:0]  data_out;
    logic        txd;
    logic        rxd;
    logic        tx_busy;
    logic        rx_busy;
    logic        rx_ready;
    logic        parity_error;
    logic        frame_error;

    // Loopback: ce trimite TX intra direct in RX
    assign rxd = txd;

    top_uart uut (
        .clk         (clk),
        .rst_n       (rst_n),
        .divizor     (divizor),
        .data_in     (data_in),
        .write_en    (write_en),
        .stop_bit    (stop_bit),
        .parity_type (parity_type),
        .parity_en   (parity_en),
        .read_en     (read_en),
        .data_out    (data_out),
        .txd         (txd),
        .rxd         (rxd),
        .tx_busy     (tx_busy),
        .rx_busy     (rx_busy),
        .rx_ready    (rx_ready),
        .parity_error(parity_error),
        .frame_error (frame_error)
    );

    initial clk = 0;
    always #0.5 clk = ~clk;

    initial begin
        $timeformat(-9, 0, " ns", 0);

        // 1. Initializare (8N1: fara paritate, 1 stop bit)
        rst_n       = 0;
        divizor     = 16'd2;
        data_in     = 8'h00;
        write_en    = 0;
        read_en     = 0;
        parity_en   = 0;
        parity_type = 0;
        stop_bit    = 0;

        // 2. Iesire din Reset
        #10 rst_n = 1;

        // 3. Trimitem primul octet: 0x52 ('R')
        #10;
        data_in  = 8'h52;
        write_en = 1;
        #2;
        write_en = 0;

        wait (rx_ready == 1);
        $display("Timp=%0t | TEST 1 OK: Trimis=0x52 ('R'), Receptionat=0x%02h", $time, data_out);

        #5 read_en = 1;
        #2 read_en = 0;
        wait (tx_busy == 0);

        // 4. Trimitem al doilea octet: 0x47 ('G')
        #20;
        data_in  = 8'h47;
        write_en = 1;
        #2;
        write_en = 0;

        wait (rx_ready == 1);
        $display("Timp=%0t | TEST 2 OK: Trimis=0x47 ('G'), Receptionat=0x%02h", $time, data_out);

        #5 read_en = 1;
        #2 read_en = 0;
    end

endmodule