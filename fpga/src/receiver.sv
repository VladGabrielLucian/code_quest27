module receiver (
    input  logic       rst_n,
    input  logic       clk,
    input  logic       rxd,
    input  logic       tick_baud,   // tick de 16x baud_rate
    input  logic       parity_en,
    input  logic       parity_type, // 0 = paritate para, 1 = paritate impara
    input  logic       stop_bit,    // 0 = 1 bit de stop, 1 = 2 biti de stop
    input  logic       read_en,
    output logic [7:0] data_out,
    output logic       rx_ready,
    output logic       rx_busy,
    output logic       parity_error,
    output logic       frame_error
);

    typedef enum logic [2:0] {
        IDLE   = 3'b000,
        START  = 3'b001,
        DATA   = 3'b010,
        PARITY = 3'b011,
        STOP   = 3'b100
    } state_t;

    state_t     state, next_state;
    logic       rxd_meta, rxd_sync;
    logic [7:0] shift_reg;
    logic [2:0] bit_count;
    logic [3:0] s_cnt;       // contor oversampling: 7 pt mijloc start, 15 pt mijloc bit date/stop
    logic       stop_count;

    // Sincronizator 2-FF pe intrarea asincrona rxd (evita metastabilitatea pe FPGA)
    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            rxd_meta <= 1'b1;
            rxd_sync <= 1'b1;
        end else begin
            rxd_meta <= rxd;
            rxd_sync <= rxd_meta;
        end
    end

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
                if (rxd_sync == 1'b0)
                    next_state = START;
            end
            START: begin
                if (tick_baud && s_cnt == 4'd7) begin
                    if (rxd_sync == 1'b0)
                        next_state = DATA;
                    else
                        next_state = IDLE; // start fals (glitch)
                end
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
            rx_busy      <= 1'b0;
            rx_ready     <= 1'b0;
            data_out     <= 8'h00;
            shift_reg    <= 8'h00;
            bit_count    <= 3'd0;
            s_cnt        <= 4'd0;
            stop_count   <= 1'b0;
            parity_error <= 1'b0;
            frame_error  <= 1'b0;
        end else begin
            if (read_en)
                rx_ready <= 1'b0;

            case (state)
                IDLE: begin
                    rx_busy    <= 1'b0;
                    s_cnt      <= 4'd0;
                    bit_count  <= 3'd0;
                    stop_count <= 1'b0;
                    if (rxd_sync == 1'b0) begin
                        rx_busy      <= 1'b1;
                        parity_error <= 1'b0;
                        frame_error  <= 1'b0;
                    end
                end

                START: begin
                    if (tick_baud) begin
                        if (s_cnt == 4'd7) begin
                            s_cnt <= 4'd0;
                            if (rxd_sync != 1'b0)
                                rx_busy <= 1'b0;
                        end else begin
                            s_cnt <= s_cnt + 4'd1;
                        end
                    end
                end

                DATA: begin
                    if (tick_baud) begin
                        if (s_cnt == 4'd15) begin
                            s_cnt                <= 4'd0;
                            shift_reg[bit_count] <= rxd_sync;
                            if (bit_count == 3'd7)
                                bit_count <= 3'd0;
                            else
                                bit_count <= bit_count + 3'd1;
                        end else begin
                            s_cnt <= s_cnt + 4'd1;
                        end
                    end
                end

                PARITY: begin
                    if (tick_baud) begin
                        if (s_cnt == 4'd15) begin
                            s_cnt        <= 4'd0;
                            parity_error <= (rxd_sync != (parity_type ? ~(^shift_reg) : (^shift_reg)));
                        end else begin
                            s_cnt <= s_cnt + 4'd1;
                        end
                    end
                end

                STOP: begin
                    if (tick_baud) begin
                        if (s_cnt == 4'd15) begin
                            s_cnt <= 4'd0;
                            if (rxd_sync != 1'b1)
                                frame_error <= 1'b1;

                            if (stop_bit && !stop_count) begin
                                stop_count <= 1'b1;
                            end else begin
                                stop_count <= 1'b0;
                                rx_busy    <= 1'b0;
                                data_out   <= shift_reg;
                                rx_ready   <= 1'b1;
                            end
                        end else begin
                            s_cnt <= s_cnt + 4'd1;
                        end
                    end
                end

                default: rx_busy <= 1'b0;
            endcase
        end
    end

endmodule
