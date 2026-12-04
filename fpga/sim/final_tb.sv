`timescale 1ns / 1ps

module tb_top_final;

    logic       clk;
    logic       rst_n;
    logic       btn_mod;
    logic       btn_culoare;
    logic       led_manual;
    logic       txd_out;
    logic       vga_hs;
    logic       vga_vs;
    logic [3:0] vga_r;
    logic [3:0] vga_g;
    logic [3:0] vga_b;

    // Constante micsorate doar pentru simulare, ca tot sistemul
    // (Debouncer + Semafor + UART + VGA) sa incapa in 1000 ns!
    top_final #(
        .CLK_FREQ    (35),    // 35 ceasuri = 1 "secunda" de simulare
        .UART_DIVIZOR(16'd1), // viteza maxima UART pt simulare
        .LIMITA_DEB  (4)      // 4 ceasuri filtru buton pt simulare
    ) uut (
        .clk        (clk),
        .rst_n      (rst_n),
        .btn_mod    (btn_mod),
        .btn_culoare(btn_culoare),
        .led_manual (led_manual),
        .txd_out    (txd_out),
        .vga_hs     (vga_hs),
        .vga_vs     (vga_vs),
        .vga_r      (vga_r),
        .vga_g      (vga_g),
        .vga_b      (vga_b)
    );

    initial clk = 0;
    always #0.05 clk = ~clk;

    initial begin
        // 1. Pornire si Reset
        rst_n       = 0;
        btn_mod     = 0;
        btn_culoare = 0;

        #5 rst_n = 1;

        // 2. MOD AUTOMAT (60 - 5 - 60):
        //     face singur Rosu -> Galben -> Verde -> Rosu
        #545;

        // 3. Apasam btn_mod -> trecem in MOD MANUAL (led_manual devine 1 prin UART!)
        btn_mod = 1; #5; btn_mod = 0;
        #95;

        // 4. Apasam btn_culoare de 3 ori -> vedem pe VGA (vga_r, vga_g) schimbarea culorilor!
        btn_culoare = 1; #5; btn_culoare = 0; // trece in GALBEN (vga_r=f, vga_g=f)
        #95;

        btn_culoare = 1; #5; btn_culoare = 0; // trece in VERDE  (vga_r=0, vga_g=f)
        #95;

        btn_culoare = 1; #5; btn_culoare = 0; // revine in ROSU  (vga_r=f, vga_g=0)
        #95;
    end

endmodule