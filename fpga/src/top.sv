`timescale 1ns / 1ps

module top_final #(
    parameter CLK_FREQ     = 100_000_000, // 100 MHz
    parameter UART_DIVIZOR = 16'd651,     // 9600 baud @ 100 MHz
    parameter LIMITA_DEB   = 1_000_000    // 10 ms filtru buton
)(
    input  logic       clk,          // ceasul placii (100 MHz)
    input  logic       rst_n,        // butonul de reset (activ pe 0)
    input  logic       btn_mod,      // buton schimbare Automat / Manual
    input  logic       btn_culoare,  // buton schimbare culoare in Manual
    output logic       led_manual,   // LED aprins cand suntem in modul Manual
    output logic       txd_out,      // iesire seriala UART
    output logic       vga_hs,       // VGA sincronizare orizontala
    output logic       vga_vs,       // VGA sincronizare verticala
    output logic [3:0] vga_r,        // VGA Rosu (4 biti)
    output logic [3:0] vga_g,        // VGA Verde (4 biti)
    output logic [3:0] vga_b         // VGA Albastru (4 biti)
);

    // Semnalele butoanelor dupa filtrare (fara vibratii)
    logic btn_mod_curat;
    logic btn_cul_curat;

    // Semnalele venite prin UART catre modulul VGA
    logic       mod_manual_vga;
    logic [1:0] culoare_vga;

    // 1. Filtru debounce pentru butonul de Mod (Automat / Manual)
    debouncer #(
        .LIMITA(LIMITA_DEB)
    ) deb_mod (
        .clk    (clk),
        .rst_n  (rst_n),
        .btn_in (btn_mod),
        .btn_out(btn_mod_curat)
    );

    // 2. Filtru debounce pentru butonul de Culoare
    debouncer #(
        .LIMITA(LIMITA_DEB)
    ) deb_cul (
        .clk    (clk),
        .rst_n  (rst_n),
        .btn_in (btn_culoare),
        .btn_out(btn_cul_curat)
    );

    // 3. Semafor + Transmisie si Receptie prin UART
    traffic_uart #(
        .CLK_FREQ    (CLK_FREQ),
        .UART_DIVIZOR(UART_DIVIZOR)
    ) sistem_uart (
        .clk           (clk),
        .rst_n         (rst_n),
        .btn_mod       (btn_mod_curat),
        .btn_culoare   (btn_cul_curat),
        .txd_out       (txd_out),
        .mod_manual_vga(mod_manual_vga),
        .culoare_vga   (culoare_vga)
    );

    // 4. Afisarea culorii pe monitorul VGA (640x480)
    uart_vga afisaj_vga (
        .clk        (clk),
        .rst_n      (rst_n),
        .culoare_vga(culoare_vga),
        .vga_hs     (vga_hs),
        .vga_vs     (vga_vs),
        .vga_r      (vga_r),
        .vga_g      (vga_g),
        .vga_b      (vga_b)
    );

    // Aprindem un LED pe placa atunci cand suntem in modul Manual
    assign led_manual = mod_manual_vga;

endmodule