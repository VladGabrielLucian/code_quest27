module transmitter (
    input  logic       clk,
    input  logic       rst_n,
    input  logic       tick_baud,   // tick de 16x baud_rate
    input  logic [7:0] data_in,
    input  logic       write_en,
    input  logic       parity_en,
    input  logic       parity_type, // 0 = paritate para, 1 = paritate impara
    input  logic       stop_bit,    // 0 = 1 bit de stop, 1 = 2 biti de stop
    output logic       txd,
    output logic       tx_empty,
    output logic       tx_busy
);

    typedef enum logic [2:0] {
        IDLE   = 3'b000,
        START  = 3'b001,
        DATA   = 3'b010,
        PARITY = 3'b011,
        STOP   = 3'b100
    } state_t;

    state_t     state, next_state;
    logic [7:0] shift_reg;
    logic [2:0] bit_count;
    logic [3:0] s_cnt;       // contor oversampling 0..15
    logic       parity_bit;
    logic       stop_count;

    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n)
            state <= IDLE;
        else
            state <= next_state;
    end

    always_comb begin
        next_state = state;
        case (state)
            IDLE: begin
                if (write_en)
                    next_state = START;
            end
            START: begin
                if (tick_baud && s_cnt == 4'd15)
                    next_state = DATA;
            end
            DATA: begin
                if (tick_baud && s_cnt == 4'd15 && bit_count == 3'd7) begin
                    if (parity_en)
                        next_state = PARITY;
                    else
                        next_state = STOP;
                end
            end
            PARITY: begin
                if (tick_baud && s_cnt == 4'd15)
                    next_state = STOP;
            end
            STOP: begin
                if (tick_baud && s_cnt == 4'd15) begin
                    if (stop_bit && !stop_count)
                        next_state = STOP;
                    else
                        next_state = IDLE;
                end
            end
            default: next_state = IDLE;
        endcase
    end

    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            txd        <= 1'b1;
            tx_busy    <= 1'b0;
            tx_empty   <= 1'b1;
            shift_reg  <= 8'h00;
            bit_count  <= 3'd0;
            s_cnt      <= 4'd0;
            parity_bit <= 1'b0;
            stop_count <= 1'b0;
        end else begin
            case (state)
                IDLE: begin
                    txd        <= 1'b1;
                    tx_busy    <= 1'b0;
                    tx_empty   <= 1'b1;
                    s_cnt      <= 4'd0;
                    bit_count  <= 3'd0;
                    stop_count <= 1'b0;
                    if (write_en) begin
                        txd        <= 1'b0; // start bit incepe imediat
                        tx_busy    <= 1'b1;
                        tx_empty   <= 1'b0;
                        shift_reg  <= data_in;
                        parity_bit <= parity_type ? ~(^data_in) : (^data_in);
                    end
                end

                START: begin
                    txd <= 1'b0;
                    if (tick_baud) begin
                        if (s_cnt == 4'd15) begin
                            s_cnt     <= 4'd0;
                            txd       <= shift_reg[0];
                            shift_reg <= {1'b0, shift_reg[7:1]};
                            bit_count <= 3'd0;
                        end else begin
                            s_cnt <= s_cnt + 4'd1;
                        end
                    end
                end

                DATA: begin
                    if (tick_baud) begin
                        if (s_cnt == 4'd15) begin
                            s_cnt <= 4'd0;
                            if (bit_count == 3'd7) begin
                                bit_count <= 3'd0;
                                txd       <= parity_en ? parity_bit : 1'b1;
                            end else begin
                                txd       <= shift_reg[0];
                                shift_reg <= {1'b0, shift_reg[7:1]};
                                bit_count <= bit_count + 3'd1;
                            end
                        end else begin
                            s_cnt <= s_cnt + 4'd1;
                        end
                    end
                end

                PARITY: begin
                    txd <= parity_bit;
                    if (tick_baud) begin
                        if (s_cnt == 4'd15) begin
                            s_cnt <= 4'd0;
                            txd   <= 1'b1;
                        end else begin
                            s_cnt <= s_cnt + 4'd1;
                        end
                    end
                end

                STOP: begin
                    txd <= 1'b1;
                    if (tick_baud) begin
                        if (s_cnt == 4'd15) begin
                            s_cnt <= 4'd0;
                            if (stop_bit && !stop_count) begin
                                stop_count <= 1'b1;
                            end else begin
                                stop_count <= 1'b0;
                                tx_busy    <= 1'b0;
                                tx_empty   <= 1'b1;
                            end
                        end else begin
                            s_cnt <= s_cnt + 4'd1;
                        end
                    end
                end

                default: begin
                    txd      <= 1'b1;
                    tx_busy  <= 1'b0;
                    tx_empty <= 1'b1;
                end
            endcase
        end
    end

endmodule
