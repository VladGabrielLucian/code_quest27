`timescale 1ns / 1ps

module traffic_uart #(
    parameter CLK_FREQ     = 100_000_000, // 100 MHz pe placa
    parameter UART_DIVIZOR = 16'd651      // 9600 baud @ 100 MHz (oversampling 16x)
)(
    input  logic       clk,
    input  logic       rst_n,
    input  logic       btn_mod,         // buton Automat / Manual
    input  logic       btn_culoare,     // buton schimbare culoare in Manual
    output logic       txd_out,         // iesire UART spre PC (mesajul cu secunde)
    output logic       mod_manual_vga,  // modul curent (catre LED)
    output logic [1:0] culoare_vga      // culoarea curenta (catre monitorul VGA)
);

    logic       mod_manual;
    logic [1:0] culoare;
    logic [5:0] sec_ramase;

    // 1. Modulul Semafor (Automat 60-5-60 si Manual)
    traffic_light #(
        .CLK_FREQ(CLK_FREQ)
    ) semafor0 (
        .clk        (clk),
        .rst_n      (rst_n),
        .btn_mod    (btn_mod),
        .btn_culoare(btn_culoare),
        .mod_manual (mod_manual),
        .culoare    (culoare),
        .sec_ramase (sec_ramase)
    );

    // Trimitem culoarea si modul direct spre VGA si LED (fara palpait)
    assign culoare_vga    = culoare;
    assign mod_manual_vga = mod_manual;

    // 2. Transformam sec_salvate (1..60) in doua cifre: zeci si unitati
    logic [5:0] sec_salvate;
    logic [5:0] ultima_sec;
    logic [3:0] zeci, unitati;

    always_comb begin
        if      (sec_salvate >= 60) begin zeci = 4'd6; unitati = sec_salvate - 6'd60; end
        else if (sec_salvate >= 50) begin zeci = 4'd5; unitati = sec_salvate - 6'd50; end
        else if (sec_salvate >= 40) begin zeci = 4'd4; unitati = sec_salvate - 6'd40; end
        else if (sec_salvate >= 30) begin zeci = 4'd3; unitati = sec_salvate - 6'd30; end
        else if (sec_salvate >= 20) begin zeci = 4'd2; unitati = sec_salvate - 6'd20; end
        else if (sec_salvate >= 10) begin zeci = 4'd1; unitati = sec_salvate - 6'd10; end
        else                        begin zeci = 4'd0; unitati = sec_salvate[3:0];  end
    end

    // 3. Mesajul caracter cu caracter (52 caractere: 0..51):
    //    "Mai sunt XX secunde pana la schimbarea semaforului\r\n"
    logic [5:0] idx;
    logic [7:0] caracter;

    always_comb begin
        case (idx)
            6'd0:  caracter = "M";
            6'd1:  caracter = "a";
            6'd2:  caracter = "i";
            6'd3:  caracter = " ";
            6'd4:  caracter = "s";
            6'd5:  caracter = "u";
            6'd6:  caracter = "n";
            6'd7:  caracter = "t";
            6'd8:  caracter = " ";
            6'd9:  caracter = 8'h30 + {4'd0, zeci};    // cifra zecilor ('0'..'6')
            6'd10: caracter = 8'h30 + {4'd0, unitati}; // cifra unitatilor ('0'..'9')
            6'd11: caracter = " ";
            6'd12: caracter = "s";
            6'd13: caracter = "e";
            6'd14: caracter = "c";
            6'd15: caracter = "u";
            6'd16: caracter = "n";
            6'd17: caracter = "d";
            6'd18: caracter = "e";
            6'd19: caracter = " ";
            6'd20: caracter = "p";
            6'd21: caracter = "a";
            6'd22: caracter = "n";
            6'd23: caracter = "a";
            6'd24: caracter = " ";
            6'd25: caracter = "l";
            6'd26: caracter = "a";
            6'd27: caracter = " ";
            6'd28: caracter = "s";
            6'd29: caracter = "c";
            6'd30: caracter = "h";
            6'd31: caracter = "i";
            6'd32: caracter = "m";
            6'd33: caracter = "b";
            6'd34: caracter = "a";
            6'd35: caracter = "r";
            6'd36: caracter = "e";
            6'd37: caracter = "a";
            6'd38: caracter = " ";
            6'd39: caracter = "s";
            6'd40: caracter = "e";
            6'd41: caracter = "m";
            6'd42: caracter = "a";
            6'd43: caracter = "f";
            6'd44: caracter = "o";
            6'd45: caracter = "r";
            6'd46: caracter = "u";
            6'd47: caracter = "l";
            6'd48: caracter = "u";
            6'd49: caracter = "i";
            6'd50: caracter = 8'h0D; // '\r' (inceput de rand)
            6'd51: caracter = 8'h0A; // '\n' (rand nou)
            default: caracter = " ";
        endcase
    end

    // 4. Trimitem mesajul complet pe UART la fiecare secunda in modul AUTOMAT
    logic       trimite;
    logic [7:0] data_tx;
    logic       write_en;
    logic       tx_busy;

    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            trimite     <= 0;
            idx         <= 0;
            sec_salvate <= 6'd60;
            ultima_sec  <= 6'd63;
            data_tx     <= 8'h00;
            write_en    <= 0;
        end else begin
            write_en <= 0;

            if (mod_manual) begin
                // In modul Manual oprim trimiterea cronometrului
                trimite    <= 0;
                idx        <= 0;
                ultima_sec <= 6'd63;
            end else if (!trimite) begin
                // Cand se schimba secunda in modul Automat, pornim mesajul
                if (sec_ramase != ultima_sec) begin
                    sec_salvate <= sec_ramase;
                    ultima_sec  <= sec_ramase;
                    idx         <= 0;
                    trimite     <= 1;
                end
            end else begin
                // Trimitem cate un caracter de fiecare data cand UART TX e liber
                if (!tx_busy && !write_en) begin
                    data_tx  <= caracter;
                    write_en <= 1;
                    if (idx == 6'd51) begin
                        trimite <= 0;
                        idx     <= 0;
                    end else begin
                        idx <= idx + 6'd1;
                    end
                end
            end
        end
    end

    // 5. Modulul UART (trimite caracterele pe txd_out catre PC la 9600 baud, 8N1)
    logic [7:0] rx_data_unused;
    logic       rx_busy_unused, rx_ready_unused, perr_unused, ferr_unused;

    top_uart uart0 (
        .clk         (clk),
        .rst_n       (rst_n),
        .divizor     (UART_DIVIZOR),
        .data_in     (data_tx),
        .write_en    (write_en),
        .stop_bit    (1'b0),
        .parity_type (1'b0),
        .parity_en   (1'b0),
        .read_en     (1'b1),
        .data_out    (rx_data_unused),
        .txd         (txd_out),
        .rxd         (1'b1),
        .tx_busy     (tx_busy),
        .rx_busy     (rx_busy_unused),
        .rx_ready    (rx_ready_unused),
        .parity_error(perr_unused),
        .frame_error (ferr_unused)
    );

endmodule