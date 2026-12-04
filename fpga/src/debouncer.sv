`timescale 1ns / 1ps

module debouncer #(
    parameter LIMITA = 1_000_000 // 10 milisecunde la ceasul de 100 MHz
)(
    input  logic clk,
    input  logic rst_n,
    input  logic btn_in,   // butonul fizic de pe placa
    output logic btn_out   // semnalul curat, fara vibratii
);

    logic        btn_sync1, btn_sync2;
    logic [19:0] cnt;

    // 1. Sincronizam butonul cu ceasul placii (2 flip-flop-uri)
    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            btn_sync1 <= 0;
            btn_sync2 <= 0;
        end else begin
            btn_sync1 <= btn_in;
            btn_sync2 <= btn_sync1;
        end
    end

    // 2. Validam apasarea doar daca butonul sta stabil 10 ms fara sa vibreze
    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            cnt     <= 0;
            btn_out <= 0;
        end else if (btn_sync2 != btn_out) begin
            if (cnt == LIMITA - 1) begin
                btn_out <= btn_sync2;
                cnt     <= 0;
            end else begin
                cnt <= cnt + 1;
            end
        end else begin
            cnt <= 0; // daca a vibrat inapoi inainte de 10 ms, o luam de la 0
        end
    end

endmodule