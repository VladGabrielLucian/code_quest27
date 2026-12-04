`timescale 1ns / 1ps

module traffic_light_tb;

    logic       clk;
    logic       rst_n;
    logic       btn_mod;
    logic       btn_culoare;
    logic       mod_manual;
    logic [1:0] culoare;

    // CLK_FREQ = 2 doar in simulare (1 "secunda" = 2 ns)
    traffic_light #(
        .CLK_FREQ(2)
    ) uut (
        .clk        (clk),
        .rst_n      (rst_n),
        .btn_mod    (btn_mod),
        .btn_culoare(btn_culoare),
        .mod_manual (mod_manual),
        .culoare    (culoare)
    );

    initial clk = 0;
    always #0.5 clk = ~clk;

    initial begin
        // 1. Pornire si Reset
        rst_n       = 0;
        btn_mod     = 0;
        btn_culoare = 0;

        #10 rst_n = 1;

        // 2. MOD AUTOMAT: face singur un ciclu complet 60 - 5 - 60
        //    Rosu (120 ns) -> Galben (10 ns) -> Verde (120 ns) -> Rosu
        #290;

        // 3. Apasam btn_mod -> trecem in MOD MANUAL (mod_manual = 1)
        btn_mod = 1; #10; btn_mod = 0;
        #90; // sta pe loc pana apasam butonul de culoare

        // 4. Apasam de 3 ori pe btn_culoare: Rosu (00) -> Galben (01) -> Verde (10) -> Rosu (00)
        btn_culoare = 1; #10; btn_culoare = 0;
        #90;

        btn_culoare = 1; #10; btn_culoare = 0;
        #90;

        btn_culoare = 1; #10; btn_culoare = 0;
        #90;

        // 5. Apasam iar btn_mod -> revine in MOD AUTOMAT
        btn_mod = 1; #10; btn_mod = 0;
    end

endmodule