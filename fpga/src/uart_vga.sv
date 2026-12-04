`timescale 1ns / 1ps

module uart_vga (
    input  logic       clk,         // ceas 100 MHz
    input  logic       rst_n,       // reset activ pe 0
    input  logic [1:0] culoare_vga, // 00 = Rosu, 01 = Galben, 10 = Verde
    output logic       vga_hs,      // sincronizare orizontala
    output logic       vga_vs,      // sincronizare verticala
    output logic [3:0] vga_r,       // Rosu (4 biti)
    output logic [3:0] vga_g,       // Verde (4 biti)
    output logic [3:0] vga_b        // Albastru (4 biti)
);

    // 1. Divizor de ceas: 100 MHz / 4 = 25 MHz (pentru VGA 640x480 @ 60Hz)
    logic [1:0] div_cnt;
    logic       pixel_tick;

    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n)
            div_cnt <= 0;
        else
            div_cnt <= div_cnt + 1;
    end

    assign pixel_tick = (div_cnt == 2'd3);

    // 2. Contoare pentru pozitia pe ecran: x (0..799) si y (0..524)
    logic [9:0] x;
    logic [9:0] y;

    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            x <= 0;
            y <= 0;
        end else if (pixel_tick) begin
            if (x == 799) begin
                x <= 0;
                if (y == 524)
                    y <= 0;
                else
                    y <= y + 1;
            end else begin
                x <= x + 1;
            end
        end
    end

    // 3. Semnalele de sincronizare VGA standard pentru 640x480
    assign vga_hs = ~((x >= 656) && (x < 752));
    assign vga_vs = ~((y >= 490) && (y < 492));

    // Zona vizibila a monitorului (640 x 480 pixeli)
    logic video_on;
    assign video_on = (x < 640) && (y < 480);

    // 4. Umplem tot ecranul cu culoarea semaforului
    always_comb begin
        if (!video_on) begin
            vga_r = 4'h0;
            vga_g = 4'h0;
            vga_b = 4'h0;
        end else begin
            case (culoare_vga)
                2'b00: begin // ROSU
                    vga_r = 4'hF;
                    vga_g = 4'h0;
                    vga_b = 4'h0;
                end
                2'b01: begin // GALBEN (Rosu + Verde = Galben)
                    vga_r = 4'hF;
                    vga_g = 4'hF;
                    vga_b = 4'h0;
                end
                2'b10: begin // VERDE
                    vga_r = 4'h0;
                    vga_g = 4'hF;
                    vga_b = 4'h0;
                end
                default: begin
                    vga_r = 4'h0;
                    vga_g = 4'h0;
                    vga_b = 4'h0;
                end
            endcase
        end
    end

endmodule