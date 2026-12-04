"""Every pin and tuning value in one place. Pins are BCM GPIO numbers, (header pin) in the comment.

If the wiring differs, change it here only. Each driver has a self-test:
python3 line_sensor.py / ultrasonic.py / motors.py / camera.py
"""

# L298N, ENA/ENB jumpers ON (speed = PWM on the IN pins). Directions: docs/LN298 motor connections.png
IN1 = 19  # (35) right side backward
IN2 = 16  # (36) right side forward
IN3 = 26  # (37) left side backward
IN4 = 20  # (38) left side forward

# IR tracker, powered from 3.3 V
IR_PINS = (17, 27, 22)  # (11, 13, 15) left, centre, right
IR_ON_LINE = 1          # output level over the black tape: read it off `python3 line_sensor.py`

# HC-SR04 front. On 5 V its Echo goes through the 1k/2k divider
US_TRIG = 23  # (16)
US_ECHO = 24  # (18)

# Camera Module 3, any CAM/DISP port
CAM_SIZE = (640, 480)  # Matei's thresholds and areas are tuned at 640 px width
CAM_FLIP = False       # True if first.jpg in the run folder is upside down (left/right arrows would swap)

# Main loop and line following: the PD from NXP 2026 "COD PERFECT", rescaled for 3 digital sensors
DT = 0.02         # s per loop = 50 Hz
KP = 40.0         # % speed difference per unit of error (error is -1..+1; NXP: 3 per Pixy pixel)
KD = 0.0          # start at 0, raise to ~0.5-1 if it wobbles (NXP: 4.5)
BASE_SPEED = 45   # %
MIN_SPEED = 35    # % where the wheels still turn on the floor: measure with `python3 motors.py`
BRAKE = 10.0      # % slower per unit of |error| (NXP BRAKE_COEFF)
LOST_ERROR = 1.5  # error used while no sensor sees the line, signed towards where it was last seen
STOP_CM = 15      # --drive stops if something is closer than this in front

LOG_DIR = "~/robot_logs"  # on the Pi's SD card, one folder per run
