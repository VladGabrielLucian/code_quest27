`timescale 1ns / 1ps

module traffic_light #(
    parameter CLK_FREQ = 100_000_000 // 100 MHz = 1 secunda pe placa
)(
    input  logic       clk,
    input  logic       rst_n,
    input  logic       btn_mod,      // buton schimbare mod (Automat / Manual)
    input  logic       btn_culoare,  // buton schimbare culoare (in Manual)
    output logic       mod_manual,   // 0 = Automat, 1 = Manual
    output logic [1:0] culoare,      // 00 = Rosu, 01 = Galben, 10 = Verde
    output logic [5:0] sec_ramase    // secunde ramase pana la schimbare (60..1 sau 5..1)
);

    parameter ROSU   = 2'b00;
    parameter GALBEN = 2'b01;
    parameter VERDE  = 2'b10;

    logic [1:0]  state, next_state;
    logic [26:0] cnt_clk;   // numara ceasul pana la 1 secunda
    logic [5:0]  secunde;   // numara secundele trecute (0..59)

    // Detectam apasarea pe buton (trecerea din 0 in 1)
    logic btn_mod_vechi, btn_cul_vechi;
    logic apasare_mod, apasare_cul;

    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            btn_mod_vechi <= 0;
            btn_cul_vechi <= 0;
        end else begin
            btn_mod_vechi <= btn_mod;
            btn_cul_vechi <= btn_culoare;
        end
    end

    assign apasare_mod = btn_mod & ~btn_mod_vechi;
    assign apasare_cul = btn_culoare & ~btn_cul_vechi;

    // 1. Comutare Automat (0) <-> Manual (1)
    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n)
            mod_manual <= 0;
        else if (apasare_mod)
            mod_manual <= ~mod_manual;
    end

    // 2. Numarator de secunde pentru modul Automat (60 - 5 - 60)
    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            cnt_clk <= 0;
            secunde <= 0;
        end else if (mod_manual || apasare_mod) begin
            cnt_clk <= 0;
            secunde <= 0;
        end else begin
            if (cnt_clk == CLK_FREQ - 1) begin
                cnt_clk <= 0;
                if ((state == ROSU   && secunde == 59) ||
                    (state == GALBEN && secunde == 4)  ||
                    (state == VERDE  && secunde == 59))
                    secunde <= 0;
                else
                    secunde <= secunde + 1;
            end else begin
                cnt_clk <= cnt_clk + 1;
            end
        end
    end

    // 3. Registrul de stare FSM
    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n)
            state <= ROSU;
        else
            state <= next_state;
    end

    // 4. Logica de schimbare a culorilor
    always_comb begin
        next_state = state;

        if (mod_manual == 1) begin
            if (apasare_cul) begin
                case (state)
                    ROSU:    next_state = GALBEN;
                    GALBEN:  next_state = VERDE;
                    VERDE:   next_state = ROSU;
                    default: next_state = ROSU;
                endcase
            end
        end else begin
            if (cnt_clk == CLK_FREQ - 1) begin
                case (state)
                    ROSU:    if (secunde == 59) next_state = GALBEN;
                    GALBEN:  if (secunde == 4)  next_state = VERDE;
                    VERDE:   if (secunde == 59) next_state = ROSU;
                    default: next_state = ROSU;
                endcase
            end
        end
    end

    // 5. Calculul secundelor ramase pana la schimbarea culorii
    always_comb begin
        case (state)
            ROSU:    sec_ramase = 6'd60 - secunde;
            GALBEN:  sec_ramase = 6'd5  - secunde;
            VERDE:   sec_ramase = 6'd60 - secunde; 
            default: sec_ramase = 6'd60;
        endcase
    end

    assign culoare = state;

endmodule